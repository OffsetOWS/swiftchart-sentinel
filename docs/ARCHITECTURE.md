# SwiftChart Sentinel — Architecture & Public Boundary

## Design Principles

1. **Isolation from Core Trading & Execution:** Sentinel owns its own configuration (`config.py`), SQLite WAL database (`sentinel.db`), provider client (`provider.py`), request budgets, and API routes (`/api/sentinel/*`). A Sentinel outage or provider rate-limit cannot interfere with SwiftChart's core crypto scanner, historical database, Telegram bot, or executor.
2. **Fail-Closed Risk Qualification:** Missing volume, stale snapshots (>2h), >5% pool price divergence, >50% liquidity collapse between observations, candle gaps, or provider-reported honeypots immediately block qualification—never coerce to pass.
3. **Zero Fabricated Data:** Missing metrics display as unavailable (`—`), not `0`. Unmet requirements are surfaced verbatim in deterministic plain-language explanations (`explanation.py`).

## Discovery & Qualification Pipeline

1. **Lease Acquisition (`store.py:acquire`):** Prevents concurrent workers sharing `sentinel.db` from duplicating provider calls.
2. **USD Stablecoin Refresh (`stablecoins.py`):** Refreshes CoinGecko's `usd-stablecoin` category IDs and merges with a static Solana stablecoin mint/ID registry.
3. **Atomic Catalog Sync (`provider.py:catalog` → `store.py:replace_catalog`):** Downloads `/coins/list?include_platform=true`, filters to verified Base58 Solana mints (mapping native SOL → `So11111111111111111111111111111111111111112`), and atomically replaces the local `catalog` index (refusing empty upstream responses).
4. **Batched On-Chain Market Scan (`provider.py:token_markets` → `catalog.py:catalog_market_assets`):** Queries `/onchain/networks/solana/tokens/multi/{addresses}?include=top_pools` in 50-mint chunks, validating token-to-pool mint agreement and base/quote orientation.
5. **Conservative Metric Tiering (`qualification.py:metric_tier`):**
   - Applies the general `$1,000,000` 24h primary-pool USD volume floor first.
   - Evaluates `ESTABLISHED`, `EMERGING`, and `WATCHLIST` thresholds on circulating market cap, primary-pool liquidity, 24h volume, and pool age.
   - Compares against prior SQLite `observations` to catch ≥50% liquidity deterioration.
6. **Rotating Multi-Timeframe Candle Validation (`service.py:refresh`):** Selects up to `SENTINEL_MAX_CANDLE_ASSETS` (default 5) least-recently-checked `ESTABLISHED`/`EMERGING` candidates per cycle, fetches pool security/holder info plus paginated `1H` (260 bars), `4H` (260 bars), and `1D` (220 bars) completed OHLCV candles, and runs `final_qualification(...)`.
7. **Spot-Only Strategy Boundary (`strategy_adapter.py`):** Only when `SENTINEL_ADMISSION_ENABLED=true` and every metric, observation, security, and candle check passes does an asset enter `analyze_spot(asset, frames)`, which enforces a strict `Long + TRADE + READY` output filter.

## Storage & Read-Path Optimization (`store.py`)

- **WAL Mode:** `PRAGMA journal_mode=WAL` lets concurrent HTTP readers run without blocking background discovery writes.
- **Compact `market_assets` Projection:** SQLite `AFTER INSERT/UPDATE/DELETE` triggers on `assets` atomically maintain a stripped `market_assets` table (omitting bulk candles/research blobs) for fast browse/search responses.
- **Trigger-Versioned In-Memory Cache:** A 1-row `snapshot_version` counter incremented by triggers on `assets`, `catalog`, and `runs` allows `/api/sentinel/universe` and `/api/sentinel/search` to serve isolated shallow-copied snapshots and cached catalog indexes while invalidating immediately on any write (including direct SQL updates).
- **Batched Local Search:** `/api/sentinel/search` matches against the cached local catalog (zero upstream CoinGecko calls per keystroke) and batch-fetches matching `market_assets` rows in 500-mint chunks.

## Customizing `SpotStrategyAdapter`

To plug a custom spot-long technical strategy into this public repository:

```python
from app.sentinel.strategy_adapter import set_strategy_adapter

class MySpotStrategy:
    def evaluate_spot(self, asset: dict, frames: dict[str, list[dict]]) -> list[dict]:
        # Evaluate frames["1h"], frames["4h"], frames["1d"] and return Long + READY + TRADE entries
        return [
            {
                "timeframe": "4h",
                "direction": "HTF_BULLISH",
                "market_regime": "TRENDING",
                "reason": "",
                "opportunities": [],
            }
        ]

set_strategy_adapter(MySpotStrategy())
```
