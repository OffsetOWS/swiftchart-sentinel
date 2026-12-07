import asyncio
from collections import Counter
from datetime import UTC, datetime
import logging
import time

from app.sentinel.config import get_sentinel_settings
from app.sentinel.catalog import catalog_market_assets
from app.sentinel.provider import CoinGeckoClient, ProviderUnavailable
from app.sentinel.qualification import final_qualification, meets_volume_floor, metric_tier, number, validated_candles, volume_floor_reason
from app.sentinel.store import SentinelStore
from app.sentinel.stablecoins import is_usd_stablecoin

logger = logging.getLogger(__name__)


from app.sentinel.strategy_adapter import analyze_spot

INTERNAL_FIELDS = ('shadow_analysis', 'shadow_qualified', 'shadow_tier', 'candle_issues')


def _shadow_summary_record(asset, analysis, *, preserved=False):
    ready_ops, developing = [], 0
    for row in analysis or ():
        for op in row.get('opportunities', ()):
            if str(op.get('direction')).lower() == 'long' and op.get('strategy_decision') == 'TRADE' and op.get('entry_status') == 'READY':
                ready_ops.append({
                    'timeframe': row.get('timeframe'),
                    'entry_zone': op.get('entry_zone'),
                    'stop_loss': op.get('stop_loss'),
                    'take_profit_1': op.get('take_profit_1'),
                    'risk_reward_ratio': op.get('risk_reward_ratio'),
                    'setup_type': op.get('setup_type'),
                })
        for candidate in (row.get('research') or {}).get('candidates', ()):
            if candidate.get('thesis', {}).get('status') == 'developing':
                developing += 1
    return {
        'mint': asset['mint'],
        'symbol': asset.get('symbol'),
        'tier': asset.get('shadow_tier') or asset.get('candidate_tier'),
        'volume_24h_usd': asset.get('volume_24h_usd'),
        'liquidity_usd': asset.get('liquidity_usd'),
        'technical_checked_at': asset.get('technical_checked_at'),
        'preserved': preserved,
        'ready_count': len(ready_ops),
        'developing_count': developing,
        'ready_opportunities': ready_ops,
        'frames': [
            {'timeframe': r.get('timeframe'), 'direction': r.get('direction'), 'market_regime': r.get('market_regime'),
             'reason': r.get('reason'), 'ready_count': len(r.get('opportunities', ()))}
            for r in (analysis or ())
        ],
    }


def _preservable_assessment(previous, asset, now, freshness_seconds):
    if not previous or previous.get('pool_address') != asset.get('pool_address'):
        return False
    checked_at = previous.get('technical_checked_at') or 0
    if checked_at <= 0 or now - checked_at < 0 or now - checked_at > freshness_seconds:
        return False
    candles = previous.get('candles') or {}
    if not any(isinstance(bars, list) and len(bars) > 0 for bars in candles.values()):
        return False
    issues = previous.get('candle_issues')
    if issues is None:
        return False
    if any(any(word in str(item).lower() for word in ('budget', 'unavailable', 'could not be reached')) for item in issues):
        return False
    return True


class SentinelService:
    def __init__(self, settings=None, store=None):
        self.settings = settings or get_sentinel_settings()
        self.store = store or SentinelStore(self.settings.sentinel_database)
        self.usd_stablecoin_ids = self.store.stablecoin_ids()
        self.task = None
        self.worker = None
        self.error = None

    async def snapshot(self, summary_only=False):
        self.usd_stablecoin_ids.update(await asyncio.to_thread(self.store.stablecoin_ids))
        result = await asyncio.to_thread(self.store.snapshot, summary_only)
        result['assets'] = [asset for asset in result['assets'] if not is_usd_stablecoin(asset,self.usd_stablecoin_ids)]
        self.apply_public_policy(result['assets'])
        result.update(enabled=True, admission_enabled=self.settings.sentinel_admission_enabled, provisional_policy=True,
            refreshing=bool(self.task and not self.task.done()), error=self.error,
            counts=dict(Counter(a['state'] for a in result['assets'])), attribution='Data by CoinGecko API',
            data_stale=bool(result['assets']) and all(a['stale'] for a in result['assets']))
        return result

    def apply_public_policy(self, assets):
        now = time.time()
        for asset in assets:
            for field in INTERNAL_FIELDS:
                asset.pop(field, None)
            asset['stale'] = now-asset['fetched_at'] > self.settings.sentinel_stale_seconds
            if asset['stale']:
                asset['qualified'] = False
                asset['analysis'] = []
                asset['state'] = 'EXCLUDED'
                asset['qualification_reasons'] = ['Market data is stale; automatic scanning is suspended.']
            elif not meets_volume_floor(asset, self.settings.sentinel_min_volume_usd):
                asset.update(qualified=False, analysis=[], state='EXCLUDED', qualification_reasons=[volume_floor_reason(self.settings)])

    async def search(self, query):
        self.usd_stablecoin_ids.update(await asyncio.to_thread(self.store.stablecoin_ids))
        result = await asyncio.to_thread(self.store.search, query, 50, self.settings.sentinel_min_volume_usd, self.usd_stablecoin_ids, summary_only=True)
        self.apply_public_policy(result['assets'])
        result.update(refreshing=bool(self.task and not self.task.done()), error=self.error)
        return result

    async def asset(self, mint):
        self.usd_stablecoin_ids.update(await asyncio.to_thread(self.store.stablecoin_ids))
        asset = await asyncio.to_thread(self.store.asset, mint)
        if asset:
            if is_usd_stablecoin(asset,self.usd_stablecoin_ids) or not meets_volume_floor(asset, self.settings.sentinel_min_volume_usd):
                return None
            self.apply_public_policy([asset])
            if not asset.get('market_research'):
                metadata = await asyncio.to_thread(self.store.research_metadata, asset)
                if metadata:
                    asset['market_research'] = metadata
        return asset

    async def refresh(self):
        lease, client, phase = None, None, 'lease'
        try:
            lease = await asyncio.to_thread(self.store.acquire, self.settings.sentinel_interval_seconds, 'coingecko_active_solana_catalog')
            if not lease:
                return
            phase = 'provider_initialization'
            client = CoinGeckoClient(self.settings, self.store)
            self.error = None
            phase = 'stablecoin_classification'
            if hasattr(client,'usd_stablecoin_ids'):
                try:
                    self.usd_stablecoin_ids.update(await client.usd_stablecoin_ids())
                except ProviderUnavailable:
                    logger.warning('Stablecoin classification refresh unavailable; verified exclusions retained.')
            phase = 'catalog'
            catalog = await client.catalog()
            catalog = [entry for entry in catalog if not is_usd_stablecoin(entry,self.usd_stablecoin_ids)]
            await asyncio.to_thread(self.store.replace_catalog, catalog)
            previous_schedule = await asyncio.to_thread(self.store.technical_schedule)
            previous_assessments = await asyncio.to_thread(self.store.previous_assessments)
            assets, pool_addresses = [], set()
            for offset in range(0, len(catalog), 50):
                phase = 'token_markets'
                batch = catalog[offset:offset+50]
                tokens, included = await client.token_markets(batch)
                checked_at = time.time()
                markets = catalog_market_assets(batch, tokens, included, checked_at)
                for asset in markets:
                    asset['technical_checked_at'] = previous_schedule.get(asset['mint'], 0)
                    if asset['pool_address']:
                        pool_addresses.add(asset['pool_address'])
                assets.extend(markets)
            now = time.time()
            metrics_passed, checked, preserved_count, shadow_records = Counter(), 0, 0, []
            # Older unassessed candidates get the next candle slots; a fixed
            # top-volume prefix must not permanently starve the rest of the catalog.
            for asset in sorted(assets, key=lambda a:(a['technical_checked_at'], -(a['volume_24h_usd'] or 0))):
                phase = 'qualification'
                tier, issues = metric_tier(asset, self.settings)
                asset['candidate_tier'] = tier
                recent = await asyncio.to_thread(self.store.previous_observation, asset['pool_address'], now)
                if (recent and now-recent['fetched_at'] <= self.settings.sentinel_stale_seconds
                    and recent['liquidity'] and asset['liquidity_usd'] is not None
                    and asset['liquidity_usd'] < recent['liquidity']*0.5):
                    asset['qualification_reasons'] = ['Critical liquidity deterioration detected.'] + issues
                    continue
                if tier == 'EXCLUDED':
                    asset['qualification_reasons'] = issues
                    continue
                metrics_passed[tier] += 1
                asset['state'] = 'WATCHLIST'
                if tier == 'WATCHLIST':
                    asset['qualification_reasons'] = ['Watchlist assets do not enter automatic technical scans.']
                    continue
                if checked >= self.settings.sentinel_max_candle_assets:
                    prev_asset = previous_assessments.get(asset['mint'])
                    if _preservable_assessment(prev_asset, asset, now, self.settings.sentinel_candle_freshness_seconds):
                        preserved_issues = list(prev_asset.get('candle_issues', []))
                        asset['candles'] = prev_asset['candles']
                        asset['security'] = prev_asset.get('security', {'status': 'unverified'})
                        asset['technical_checked_at'] = prev_asset['technical_checked_at']
                        asset['candle_issues'] = preserved_issues
                        previous = await asyncio.to_thread(self.store.previous_observation, asset['pool_address'], now-self.settings.sentinel_liquidity_observation_seconds)
                        final_qualification(asset, tier, self.settings, previous, now, preserved_issues)
                        preserved_count += 1
                        if asset['qualified']:
                            asset['analysis'] = list(prev_asset.get('analysis') or [])
                            if not asset['analysis']:
                                try:
                                    asset['analysis'] = await asyncio.to_thread(analyze_spot, asset, asset['candles'])
                                except Exception:
                                    asset.update(qualified=False, state='WATCHLIST', analysis=[], qualification_reasons=['Technical analysis is temporarily unavailable.'])
                                    logger.warning('Sentinel strategy evaluation failed; asset removed from automatic scans.')
                        elif asset.get('shadow_qualified'):
                            shadow_out = list(prev_asset.get('shadow_analysis') or [])
                            if not shadow_out:
                                try:
                                    shadow_out = await asyncio.to_thread(analyze_spot, asset, asset['candles'])
                                except Exception:
                                    shadow_out = []
                                    logger.warning('Sentinel shadow strategy evaluation failed on preserved assessment.')
                            asset['shadow_analysis'] = shadow_out
                            shadow_records.append(_shadow_summary_record(asset, shadow_out, preserved=True))
                        continue
                    asset['qualification_reasons'] = ['Candle qualification is queued within the request budget.']
                    continue
                checked += 1
                asset['technical_checked_at'] = now
                try:
                    metadata = await client.token_info(asset['pool_address'])
                    info = next((t.get('attributes', {}) for t in metadata.get('data', []) if t.get('attributes', {}).get('address') == asset['mint']), {})
                    holders = info.get('holders') or {}
                    asset['security'] = {'status':'provider_reported' if info else 'unverified', 'honeypot':info.get('is_honeypot'),
                        'gt_verified':info.get('gt_verified'), 'holder_count':holders.get('count'),
                        'top_10_percentage':number((holders.get('distribution_percentage') or {}).get('top_10')),
                        'holders_updated_at':holders.get('last_updated')}
                    # A provider's unknown string must never coerce to a safe/true classification.
                    if info.get('is_honeypot') is True or info.get('is_honeypot') == 'true':
                        issues.append('Provider reports a honeypot.')
                    for timeframe in ('1h','4h','1d'):
                        payload = await client.candles(asset['pool_address'], asset['mint'], timeframe)
                        if asset['mint'] not in {payload.get('meta', {}).get(side, {}).get('address') for side in ('base','quote')}:
                            issues.append('Candle token identity is unverified.')
                            continue
                        bars, candle_issues = validated_candles(payload, timeframe, now)
                        asset['candles'][timeframe] = bars
                        issues.extend(candle_issues)
                except ProviderUnavailable as exc:
                    issues.append(str(exc))
                asset['candle_issues'] = list(issues)
                previous = await asyncio.to_thread(self.store.previous_observation, asset['pool_address'], now-self.settings.sentinel_liquidity_observation_seconds)
                final_qualification(asset, tier, self.settings, previous, now, issues)
                if asset['qualified']:
                    try:
                        asset['analysis'] = await asyncio.to_thread(analyze_spot, asset, asset['candles'])
                    except Exception:
                        asset.update(qualified=False, state='WATCHLIST', analysis=[], qualification_reasons=['Technical analysis is temporarily unavailable.'])
                        logger.warning('Sentinel strategy evaluation failed; asset removed from automatic scans.')
                elif asset.get('shadow_qualified'):
                    try:
                        shadow_out = await asyncio.to_thread(analyze_spot, asset, asset['candles'])
                    except Exception:
                        shadow_out = []
                        logger.warning('Sentinel shadow strategy evaluation failed; public admission remains disabled.')
                    asset['shadow_analysis'] = shadow_out
                    shadow_records.append(_shadow_summary_record(asset, shadow_out, preserved=False))
            result = {'assets':assets, 'updated_at':datetime.now(UTC).isoformat(), 'discovered_pools':len(pool_addresses), 'discovered_assets':len(assets),
                'coverage':{'partial':False, 'source':'coingecko_active_solana_catalog', 'catalog_tokens':len(catalog),
                    'market_tokens_checked':len(assets), 'market_data_unavailable':sum(a['discovery_status'] != 'available' for a in assets),
                    'technical_checks_partial':sum(metrics_passed[tier] for tier in ('ESTABLISHED','EMERGING')) > (checked + preserved_count),
                    'note':'Eligible non-USD-stablecoin CoinGecko Solana mints checked; onchain data availability and technical eligibility are separate.'},
                'metrics_passed_by_candidate_tier':dict(metrics_passed), 'candle_assets_checked':checked,
                'candle_assets_preserved':preserved_count, 'provider_requests':client.requests,
                'shadow_summary':{
                    'evaluated_assets': len(shadow_records),
                    'ready_opportunities': sum(r['ready_count'] for r in shadow_records),
                    'developing_setups': sum(r['developing_count'] for r in shadow_records),
                },
                'shadow_records': shadow_records}
            phase = 'snapshot_commit'
            await asyncio.to_thread(self.store.save, result)
        except ProviderUnavailable as exc:
            self.error = str(exc)
        except Exception as exc:
            self.error = 'Sentinel discovery is temporarily unavailable.'
            logger.warning('Sentinel discovery failed phase=%s error_type=%s; prior snapshot retained and freshness checks remain active.', phase, type(exc).__name__)
        finally:
            try:
                if client is not None:
                    try:
                        await client.close()
                    except Exception as exc:
                        logger.warning('Sentinel provider cleanup failed error_type=%s.', type(exc).__name__)
            finally:
                if lease is not None:
                    try:
                        await asyncio.to_thread(self.store.release, lease)
                    except Exception as exc:
                        logger.warning('Sentinel lease cleanup failed error_type=%s.', type(exc).__name__)

    def trigger(self):
        if not self.task or self.task.done():
            self.task = asyncio.create_task(self.refresh())

    async def loop(self):
        failures = 0
        while True:
            self.trigger()
            # Measure the interval from completion so cooldown cannot skip every
            # other scheduled run when discovery takes longer than a moment.
            try:
                await self.task
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.error = 'Sentinel discovery is temporarily unavailable.'
                logger.warning('Sentinel worker cycle failed error_type=%s; retry remains scheduled.', type(exc).__name__)
            failures = failures + 1 if self.error else 0
            delay = self.settings.sentinel_interval_seconds
            if failures and 'budget' not in self.error.lower():
                delay = min(delay, 60 * 2 ** min(failures - 1, 6))
            await asyncio.sleep(delay)


_service = None


def get_sentinel_service():
    global _service
    if _service is None:
        _service = SentinelService()
    return _service


def start_sentinel_worker():
    if not get_sentinel_settings().sentinel_enabled:
        return
    service = get_sentinel_service()
    if service.worker is None or service.worker.done():
        service.worker = asyncio.create_task(service.loop())


async def stop_sentinel_worker():
    if _service:
        tasks = [task for task in (_service.worker, _service.task) if task and not task.done()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
