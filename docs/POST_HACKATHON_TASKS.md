# Post-Hackathon Engineering Tasks

The following engineering follow-ups were identified during the December 11, 2026 production-readiness audit and intentionally deferred until after the CoinGecko × Superteam Solana Hackathon submission so qualification thresholds, primary-pool selection logic, and strategy parameters remain frozen through judging.

---

## Task 1: Investigate Eligibility-Aware Primary-Pool Selection (`SOL` Pool-Age Exclusion)

- **Status:** Planned (Post-Hackathon)
- **Priority:** High
- **Affected Modules:** `backend/app/sentinel/qualification.py`, `backend/app/sentinel/catalog.py`, `backend/tests/test_sentinel.py`

### Problem Statement
Sentinel currently selects a token's primary Solana DEX pool strictly by highest reported `reserve_in_usd` (`liquidity_usd`) among pools returned by CoinGecko's `/onchain/networks/solana/tokens/multi/{addresses}?include=top_pools` endpoint.

During live production verification on December 11, 2026, canonical wrapped `SOL` (`So11111111111111111111111111111111111111112`) selected a newly deployed high-reserve pool (`pool_age_days: 5.69`, `liquidity_usd: ~$1.82B`, `volume_24h_usd: ~$6.35M`). Because the pool was younger than the 30-day `WATCHLIST` pool-age floor, `SOL` was classified as `EXCLUDED` (`Not qualified`) even though established SOL/USDC pools on Raydium/Orca/Meteora have multi-year histories and deep liquidity.

### Scope of Investigation
1. Evaluate a deterministic, fail-closed **eligibility-aware primary-pool selection** policy (for example, preferring the highest-liquidity pool that satisfies the minimum 30-day pool-age and `$200,000` 24h volume floors before falling back to raw highest liquidity when no pool meets eligibility criteria).
2. Ensure the policy **does not** weaken any existing market-cap, liquidity, `$200K` volume, pool-age, price-divergence, liquidity-retention, or candle-continuity thresholds.
3. Verify base/quote orientation and multi-pool price-divergence checks remain intact across all candidate pools.
4. Validate with unit and regression tests covering:
   - Mature token with a newly created higher-TVL pool alongside an established ≥30-day liquid pool (e.g., `SOL` fixture).
   - Newly launched token where *all* pools are <30 days old (must still fail closed to `EXCLUDED`).
   - Pool-switch invalidation behavior under the 6-hour candle preservation window.
   - Full offline soak replay before any staging or production rollout.
