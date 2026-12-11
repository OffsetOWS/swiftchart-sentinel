# SwiftChart Sentinel — Architecture & Public Boundary

## Design Principles

1. **Isolation from Core Trading & Execution:** Sentinel owns its own configuration (`config.py`), SQLite WAL database (`sentinel.db`), provider client (`provider.py`), request budgets, and API routes (`/api/sentinel/*`). A Sentinel outage or provider rate-limit cannot interfere with SwiftChart's core crypto scanner, historical database, Telegram bot, or executor.
2. **Fail-Closed Risk Qualification:** Missing volume, stale snapshots (>2h), >5% pool price divergence, >50% liquidity collapse between observations, candle gaps, or provider-reported honeypots immediately block qualification—never coerce to pass.
3. **Zero Fabricated Data:** Missing metrics display as unavailable (`—`), not `0`. Unmet requirements are surfaced verbatim in deterministic plain-language explanations (`explanation.py`).

## Discovery & Qualification Pipeline

1. **Lease Acquisition (`store.py:acquire`):** Prevents concurrent workers sharing `sentinel.db` from duplicating provider calls.
2. **USD Stablecoin Refresh (`stablecoins.py`):** Refreshes CoinGecko's `usd-stablecoin` category IDs and merges with a static Solana stablecoin mint/ID registry.
3. **Atomic Catalog Sync (`provider.py:catalog` → `store.py:replace_catalog`):** Downloads `/coins/list?include_platform=true`, filters to verified Base58 Solana mints (mapping native SOL → `So11111111111111111111111111111111111111112`), and atomically replaces the local `catalog` index (refusing empty upstream responses).
4. **Batched On-Chain Market Scan (`provider.py:token_markets` → `catalog.py:catalog_market_assets`):** Queries `/onchain/networks/solana/tokens/multi/{addresses}?include=top_pools` in 50-mint chunks, validating token-to-pool mint agreement and base/quote orientation, and selecting the highest-liquidity (`reserve_in_usd`) pool as the primary pool. *(Note: if a mature token's highest-liquidity pool is newer than the 30-day Watchlist age floor, conservative gating fails closed to `EXCLUDED`; eligibility-aware primary-pool selection is tracked post-hackathon in [`docs/POST_HACKATHON_TASKS.md`](POST_HACKATHON_TASKS.md).)*
5. **Conservative Metric Tiering (`qualification.py:metric_tier`):**
   - Applies the general `$200,000` 24h primary-pool USD volume floor consistently across discovery, search, detail, and all tiers (`ESTABLISHED`, `EMERGING`, `WATCHLIST`).
   - Evaluates `ESTABLISHED`, `EMERGING`, and `WATCHLIST` thresholds on circulating market cap (`$50M` / `$5M` / `$1M`), primary-pool liquidity (`$2M` / `$500K` / `$100K`), 24h volume (`$200K`), and pool age (`180d` / `90d` / `30d`).
   - Compares against prior SQLite `observations` to catch ≥50% liquidity deterioration.
6. **Rotating Multi-Timeframe Candle Validation & Freshness Preservation (`service.py:refresh`):** Selects up to `SENTINEL_MAX_CANDLE_ASSETS` (default **10**) least-recently-checked `ESTABLISHED`/`EMERGING` candidates per cycle, fetches pool security/holder info plus paginated `1H` (260 bars), `4H` (260 bars), and `1D` (220 bars) completed OHLCV candles, and runs `final_qualification(...)`. Previously valid candle and security assessments are preserved across rotation cycles for up to `SENTINEL_CANDLE_FRESHNESS_SECONDS` (default **6 hours**) while still re-checking live metrics on every cycle and immediately failing closed if the pool changes, liquidity collapses, volume drops below `$200,000`, or price consistency fails.
7. **Isolated Shadow Analysis & Spot-Only Strategy Boundary (`strategy_adapter.py`):** While `SENTINEL_ADMISSION_ENABLED=false`, assets clearing every mandatory metric, observation, security, and candle gate (`shadow_qualified=True`) run `analyze_spot(asset, frames)` into an internal-only `shadow_evaluations` SQLite table so Sentinel can continuously measure genuine opportunities without publishing unvalidated trades. Public `/api/sentinel/*` routes strip all internal shadow fields and only expose setups when `SENTINEL_ADMISSION_ENABLED=true`, strictly enforcing `Long + TRADE + READY`.

## Storage & Read-Path Optimization (`store.py`)

- **WAL Mode:** `PRAGMA journal_mode=WAL` lets concurrent HTTP readers run without blocking background discovery writes.
- **Compact `market_assets` Projection:** SQLite `AFTER INSERT/UPDATE/DELETE` triggers on `assets` atomically maintain a stripped `market_assets` table (omitting bulk candles/research blobs) for fast browse/search responses.
- **Trigger-Versioned In-Memory Cache:** A 1-row `snapshot_version` counter incremented by triggers on `assets`, `catalog`, and `runs` allows `/api/sentinel/universe` and `/api/sentinel/search` to serve isolated shallow-copied snapshots and cached catalog indexes while invalidating immediately on any write (including direct SQL updates).
- **Batched Local Search:** `/api/sentinel/search` matches against the cached local catalog (zero upstream CoinGecko calls per keystroke) and batch-fetches matching `market_assets` rows in 500-mint chunks.

## Post-Signal AI Research Layer (`AI Research Insight`)

In live production at `https://swiftchart.xyz`, both Crypto Scan and Sentinel share a post-signal AI research service designed around a strict separation of authority (**SwiftChart finds the trade; AI explains the trade**). The standalone public backend omits this private service and its knowledge files; the public frontend (`AIResearchPanel.jsx`, `aiResearch.js`) preserves the production UI contract cleanly.

1. **Strict `READY` Qualification Gate:** The workflow is strictly `Market Data -> Quantitative Strategy -> Signal Qualification -> Confirmed READY Signal -> AI Research Insight`. Discovery, catalog refreshes, qualification checks, developing/pending setups, and rejected setups never invoke an LLM.
2. **Proprietary Knowledge Base & Selective Point-in-Time Retrieval:** A private, server-side sanitized knowledge base (`swiftchart-kb-v2`) retrieves only the domain slices relevant to the verified signal's regime, setup family, target execution mode (`two_stage_50_50` vs. `single_target_full_exit`), and Sentinel on-chain risk context. Historical performance notes enforce a strict pre-signal timestamp filter (zero look-ahead bias) and run forbidden-substring sanitization prior to outbound dispatch.
3. **Read-Only Narrative Authority & Quantitative Grounding Validation:** The AI layer synthesizes verified post-signal quantitative evidence and on-chain context into a single cohesive 3–4 paragraph `AI Research Insight` narrative. A strict validator parses the JSON output and rejects fabricated prices or dollar figures not backed by verified evidence, direction contradictions, internal engineering jargon, prohibited claims, or target-scaling mismatches.
4. **Free-Model-Only, Zero-Retention & Deterministic Fallback:** Production routes to `meta/muse-ember-1.1:free` through OpenRouter with `OPENROUTER_ALLOW_PAID_MODELS=false` (blocking any automatic paid-model fallback), `OPENROUTER_DATA_COLLECTION=deny`, per-minute rate limits, and a daily request budget. Whenever OpenRouter is unconfigured, rate-limited, budget-exhausted, unreachable, or fails grounding validation, the service automatically returns a deterministic quantitative research brief grounded solely in verified evidence.
5. **Asynchronous Caching, Deduplication & Private Boundary:** Reports are generated asynchronously off the signal-delivery path, persisted in an isolated SQLite database (`ai_research.db`) keyed by material signal fingerprint, and deduplicated via singleflight tasks. Proprietary strategy source code, private methodology knowledge files, API keys, and raw database dumps remain strictly server-side and are never included in this public repository or sent to clients.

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
