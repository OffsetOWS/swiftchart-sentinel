# SwiftChart Sentinel

**A Solana trading intelligence and opportunity qualification platform powered by CoinGecko API — built so an asset must earn the right to be analyzed, not another noisy token screener.**

- **Live Production App:** [https://swiftchart.xyz](https://swiftchart.xyz) (open the centered **Sentinel** tab)
- **Public GitHub Repository:** [https://github.com/OffsetOWS/swiftchart-sentinel](https://github.com/OffsetOWS/swiftchart-sentinel)
- **Demo Video (≤ 3:00):** *Pending final public upload (YouTube / Loom / X) — cinematic motion design complete; public link will be added prior to Superteam Earn submission.*
- **Hackathon Track:** *Long Tail: Trading & Financial Markets with Coingecko Data* (CoinGecko API × Superteam Solana Hackathon, Dec 1–15, 2026)
- **Market Data Attribution:** Market and on-chain token data provided by [CoinGecko API](https://www.coingecko.com/en/api) (*"Data by CoinGecko API"* is displayed across Sentinel list and asset detail views in accordance with the CoinGecko Attribution Guide).

---

## The Problem & What SwiftChart Sentinel Does

Long-tail Solana markets do not lack token screeners—they lack **risk-first opportunity qualification**. Thousands of listed SPL tokens suffer from thin DEX liquidity, ephemeral volume spikes, broken multi-timeframe candle histories, duplicate tickers across unrelated mints, or honeypot/concentration risks. Conventional screeners rank raw volume or price movers and leave traders to discover structural flaws after entering a position.

**SwiftChart Sentinel is a Solana trading intelligence and opportunity qualification platform—not another token screener.** Its core thesis is simple: **an asset must earn the right to be analyzed.**

Sentinel continuously indexes CoinGecko's active Solana catalog (~6,900+ SPL mints), enforces a strict **$200,000 primary-pool 24h volume floor**, excludes USD stablecoins, verifies pool-level liquidity, pool age, sustained liquidity retention, price consistency, security signals, and continuous **1H / 4H / 1D** OHLCV candle history, and surfaces every blocking risk in plain language. Unqualified, stale, or data-incomplete tokens never become trading setups—traders see exact numbers and exact reasons why an asset is held on the Watchlist or excluded.

---

## Production Screenshots (`https://swiftchart.xyz`)

Captured directly from the live December 10 production deployment (`https://swiftchart.xyz`, unauthenticated judge view):

| Sentinel Solana Watchlist | Local Full-Catalog Search (`JUP`) |
| --- | --- |
| ![Sentinel Solana Watchlist](docs/screenshots/01-sentinel-watchlist.png) | ![Sentinel Full-Catalog Search](docs/screenshots/02-sentinel-search.png) |

| Streamlined Sentinel Asset Detail & Qualification Status (`JUP`) | Live Trade Ladder & Post-Signal `AI Research Insight` (`SOL/USDT`) |
| --- | --- |
| ![Sentinel JUP Asset Detail](docs/screenshots/03-sentinel-asset-detail.png) | ![SwiftChart Trade Ladder and AI Research Insight](docs/screenshots/04-swiftchart-crypto-scan.png) |

---

## How Coingecko API is used

CoinGecko Pro API is the core data backbone driving Sentinel's discovery, qualification, and research pipeline (`backend/app/sentinel/provider.py` and `catalog.py`):

1. **Full Active Solana Catalog (`/coins/list?include_platform=true`):** Indexes every active CoinGecko listing with a verified Solana platform mint (deduplicated strictly by canonical SPL mint address, never by ticker symbol).
2. **USD Stablecoin Classification (`/coins/markets?vs_currency=usd&category=usd-stablecoin`):** Dynamically identifies USD stablecoins alongside a static mint/ID guard so stablecoins are excluded from spot-long discovery.
3. **Batched On-Chain Solana Market Data (`/onchain/networks/solana/tokens/multi/{addresses}?include=top_pools`):** Fetches up to 50 SPL mints per request across the entire active catalog with no arbitrary top-page cap, capturing circulating market cap, FDV, primary DEX pool liquidity, 24h volume, pool creation age, 24h buy/sell transaction counts, and multi-pool reserve breakdowns.
4. **Token Security & Holder Metadata (`/onchain/networks/solana/pools/{pool_address}/info`):** Retrieves provider-reported honeypot flags, holder counts, and top-10 holder concentration for candle-eligible candidates. Provider-reported honeypots block qualification; missing fields remain explicitly marked as unverified.
5. **Paginated Multi-Timeframe OHLCV Candles (`/onchain/networks/solana/pools/{pool_address}/ohlcv/{timeframe}`):** Fetches **260 completed 1H bars**, **260 completed 4H bars**, and **220 completed 1D bars** (paging backward across CoinGecko's per-request range window and stripping forming candles) to verify continuity and freshness before any technical evaluation.
6. **Budget, Cache & Rate-Limit Stewardship:** Every upstream HTTP call uses `x-cg-pro-api-key` via `SecretStr` (never leaked in logs or client bundles), enforces 1.2-second request spacing, persists response caches and cycle/daily/monthly credit counters in SQLite (`250/cycle`, `5,000/day`, `150,000/month`), assesses up to **10 candle candidates per cycle**, and preserves valid candle assessments within a **6-hour freshness window** to prevent unnecessary qualification resets across rotation cycles.

---

## How Solana is used

Sentinel is purpose-built for **Solana on-chain spot markets**:

- **Canonical SPL Mint Identity:** Every asset is keyed and validated by its exact Base58 Solana mint address (`[1-9A-HJ-NP-Za-km-z]{32,44}`). Native `SOL` is explicitly mapped to its canonical wrapped SOL pool identity (`So11111111111111111111111111111111111111112`). Duplicate tickers from unrelated mints never collide.
- **Primary Solana DEX Pool Verification:** Evaluates actual Solana DEX pools (Raydium, Meteora, Orca, PumpSwap, etc.), selecting the highest-liquidity (`reserve_in_usd`) pool returned by CoinGecko Onchain and verifying base/quote orientation so token price, 24h volume, liquidity, pool age, and 24h buyer/seller activity correspond strictly to the target SPL mint.
- **Conservative On-Chain Qualification Tiers:**
  - **General Volume Floor:** Inclusive **$200,000 minimum 24h USD volume** in the selected primary Solana pool across all tiers, search results, and detail views. Missing/invalid volume fails closed.
  - **Tier Thresholds:** `ESTABLISHED` (≥ \$50M mcap, ≥ \$2M liquidity, ≥ \$200K volume, ≥ 180d pool age), `EMERGING` (≥ \$5M mcap, ≥ \$500K liquidity, ≥ \$200K volume, ≥ 90d age), `WATCHLIST` (≥ \$1M mcap, ≥ \$100K liquidity, ≥ \$200K volume, ≥ 30d age).
  - **Sustained Liquidity, Freshness & Shadow Analysis:** Tracks historical pool observations in SQLite to detect >50% liquidity deterioration, rejects >5% token-vs-pool price divergence, requires gap-free/fresh 1H/4H/1D candle history, preserves valid candle assessments for up to 6 hours across rotation cycles (while immediately invalidating on pool changes or live metric failures), suspends stale snapshots after 2 hours, and separates internal shadow technical evaluation (`shadow_evaluations`) from public signal admission.
- **Spot-Only Long Boundary:** Solana on-chain spot outputs pass through a strict **Long + READY + TRADE** adapter boundary (`backend/app/sentinel/strategy_adapter.py`). Short-selling setups are never emitted for Solana spot assets, and no wallet signing or automated execution is triggered.

---

## What was built from 1 Dec onwards

SwiftChart is an existing Crypto technical-scanning terminal. **All Sentinel functionality was built newly from 2 December 2026 onward** for this hackathon, cleanly isolated from pre-existing SwiftChart systems:

### Newly Built for This Hackathon (Dec 2–10, 2026)
- **CoinGecko Pro API Solana Client (`backend/app/sentinel/provider.py`):** Rate-limited client, persistent SQLite response cache, cycle/daily/monthly credit counters, full Solana catalog pagination, 50-mint on-chain batching, and multi-page 1H/4H/1D candle history retrieval.
- **Canonical Solana Catalog & Stablecoin Exclusion (`catalog.py`, `stablecoins.py`, `stablecoin_registry.py`):** Mint-keyed deduplication, native-to-wrapped SOL mapping, base/quote orientation validation, and automatic USD stablecoin filtering.
- **Risk-First Qualification, Candle Preservation & Deterministic Explanations (`qualification.py`, `explanation.py`, `research.py`, `service.py`):** Multi-tier metrics, inclusive \$200K primary-pool volume floor, 10-asset/cycle rotating candle validation with 6-hour freshness-bounded preservation, pool-observation liquidity collapse checks, 1H/4H/1D candle gap/freshness validation, honeypot blocking, isolated shadow technical analysis, and read-only plain-language risk breakdowns.
- **Isolated SQLite WAL Persistence & High-Concurrency Read Cache (`store.py`):** Dedicated `sentinel.db` in WAL mode with atomic trigger-maintained `market_assets` projections, trigger-versioned in-memory summary/catalog caching, batched search queries, lease coordination, internal `shadow_evaluations` audit storage, and qualification transition history.
- **Spot-Only Strategy Adapter Boundary (`strategy_adapter.py`):** Clean `SpotStrategyAdapter` interface enforcing Long + READY + TRADE spot-only output separation.
- **Shared Post-Signal AI Research Engine (`AI Research Insight`):** Asynchronous, cached, post-signal market research synthesis integrated natively across SwiftChart Crypto Scan and Sentinel via OpenRouter (`meta/muse-ember-1.1:free` default, `OPENROUTER_ALLOW_PAID_MODELS=false`, `OPENROUTER_DATA_COLLECTION=deny`), backed by SwiftChart's server-side proprietary knowledge base (`swiftchart-kb-v2`), selective point-in-time retrieval, strict `READY`-only qualification gating, quantitative grounding validation, rate/budget guards, and deterministic fallback briefs.
- **Native Sentinel UI (`frontend/src/components/Sentinel*.jsx`, `frontend/src/components/AIResearchPanel.jsx`, `frontend/src/components/SignalDetail.jsx`, `frontend/src/lib/sentinel*.js`):** Centered **Sentinel** navigation tab, Qualified/Setups/Watchlist browse views, zero-API-cost local full-catalog search, streamlined Solana asset detail view with plain-language qualification explanations, native `TradeLadder` and `AI Research Insight` presentation for confirmed setups, and `"Data by CoinGecko API"` attribution across list and detail views.
- **Production Hardening & Live Releases (Dec 4–10, 2026):** Offline 900-second release-soak qualification with captured CoinGecko fixtures and concurrent bot-writer stress, protected staging validation, rollback-safe API production rollouts on `https://api.swiftchart.xyz`, and live website publication on `https://swiftchart.xyz`.

### Pre-Existing SwiftChart Components (Built Before Dec 1 — Not Claimed as New Hackathon Work)
- Core SwiftChart Crypto perpetual scanner, proprietary technical strategy/decision rules, Telegram alert bot, execution service, and the previously completed monochrome terminal design system.

---

## Architecture

```mermaid
flowchart LR
  CG["CoinGecko Pro API\n(Catalog, Solana Onchain, OHLCV)"] --> P["Rate-Limited Provider\n(Cache + Credit Budgets)"]
  P --> C["Solana Mint & Pool\nCanonicalizer"]
  C --> Q["Conservative Qualification\n($200K Vol Floor + Tier + Candles)"]
  Q --> S["Isolated SQLite WAL Store\n(Trigger-Versioned Cache)"]
  S --> A["SpotStrategyAdapter\n(Long + READY + TRADE Only)"]
  A --> AI["Post-Signal AI Research Engine\n(Async, Cached, Free-Only + Fallback)"]
  S --> E["Deterministic Risk &\nResearch Explainer"]
  S --> API["FastAPI /api/sentinel/* & /api/research/*"]
  A --> API
  AI --> API
  E --> API
  API --> UI["React + Vite Sentinel UI\n(Trade Ladder + AI Research Insight)"]
```

### Post-Signal `AI Research Insight` Pipeline (Production)
In live production on `https://swiftchart.xyz`, confirmed setups across Crypto Scan and Sentinel share a post-signal AI research service built around one rule: **SwiftChart finds the trade; AI explains the trade.**

- **Strict `READY` Qualification Gate:** The pipeline runs strictly post-signal (`Market Data -> Quantitative Strategy -> Signal Qualification -> Confirmed READY Signal -> AI Research Insight`). Discovery, catalog syncs, Watchlist checks, developing/pending setups, and rejected setups never invoke an LLM.
- **Proprietary Knowledge Base & Selective Point-in-Time Retrieval:** A private, server-side sanitized knowledge base (`swiftchart-kb-v2`) supplies only the methodology slices relevant to the signal's regime, setup family, execution mode, and Sentinel on-chain risk context. Historical performance context enforces a strict pre-signal timestamp filter (zero look-ahead bias) and blocks any forbidden substrings before leaving the server.
- **Output Schema & Quantitative Grounding Validation:** Every LLM response is parsed and verified against the quantitative evidence bundle before caching or display—rejecting fabricated prices or dollar figures, direction contradictions, internal engineering jargon, prohibited claims, or mismatched TP1/TP2 execution rules.
- **Deterministic Fallback & Budget Protection:** Production routes exclusively to free OpenRouter models (`meta/muse-ember-1.1:free`, `OPENROUTER_ALLOW_PAID_MODELS=false`, `OPENROUTER_DATA_COLLECTION=deny`) with per-minute rate limits, daily request budgets, singleflight deduplication, and SQLite fingerprint caching (`ai_research.db`). Whenever OpenRouter is unconfigured, rate-limited, budget-exhausted, unreachable, or fails grounding validation, the service automatically serves a deterministic quantitative research brief grounded strictly in verified evidence.

### Public vs. Proprietary Boundary
This public repository contains the **complete, runnable Sentinel discovery, qualification, persistence, research/explanation, API, and frontend codebase** built for the hackathon. SwiftChart's pre-existing proprietary trading strategy rules (`backend/app/strategy/`) and server-side AI research service/knowledge base (`swiftchart-kb-v2` and `/api/research/*`) remain private behind clean boundaries (`SpotStrategyAdapter` in `backend/app/sentinel/strategy_adapter.py`). By default, `ReferenceNoTradeAdapter` runs cleanly without fabricating signals; developers can attach any custom `SpotStrategyAdapter` implementation locally. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for full details.

---

## Installation & Local Setup

### Prerequisites
- Python **3.12+**
- Node.js **20+** (or 22+)
- A [CoinGecko Pro API](https://www.coingecko.com/en/api) key (required for live discovery; unit tests run fully offline without a key)

### 1. Clone & Configure Environment
```bash
git clone https://github.com/OffsetOWS/swiftchart-sentinel.git
cd swiftchart-sentinel
cp .env.example .env
# Edit .env and set COINGECKO_API_KEY=<your-pro-api-key>
# Keep SENTINEL_ADMISSION_ENABLED=false unless reviewing qualification behavior
```

### 2. Run the Sentinel Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Verify all 78 Sentinel backend tests pass offline (no API key needed)
PYTHONPATH=. pytest -q tests/

# Start the Sentinel API server (http://127.0.0.1:8000)
PYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Verify health:
```bash
curl http://127.0.0.1:8000/health
```

### 3. Run the Sentinel Frontend
In a second terminal:
```bash
cd frontend
npm install

# Verify all 25 Sentinel frontend unit tests pass
npm test

# Start the local Vite dev server (proxies /api and /health to http://127.0.0.1:8000)
npm run dev
```

Open **http://localhost:5173** in your browser. Once the initial CoinGecko catalog discovery cycle finishes, browse the **Watchlist**, search any Solana token by name/ticker/mint, and inspect live market metrics and qualification explanations.

---

## Known Limitations & Honest Disclosure

- **Automatic Admission Remains Disabled (`SENTINEL_ADMISSION_ENABLED=false`):** In live production on `https://swiftchart.xyz`, Sentinel discovery, catalog search, asset intelligence, and internal shadow strategy evaluation are live, while automatic public admission into technical setup alerts remains deliberately off pending empirical review (for example, live `JUP` meets market/liquidity/volume checks but is held on `Watchlist` due to recorded 1H/4H candle gaps).
- **No Fabricated Signals or Profit Claims:** Sentinel never invents prices, fills missing OHLCV bars, or manufactures actionable setups to populate the UI. When no asset clears every qualification and strategy gate, the `Qualified` and `Setups` tabs accurately report zero active entries.
- **No Automated Execution or Wallet Signing:** Sentinel is strictly an analytical discovery and risk-qualification system—it does not connect wallets, sign transactions, or submit on-chain orders.
- **Highest-Liquidity Primary Pool Selection & `SOL` Pool-Age Limitation:** Sentinel currently selects each token's primary Solana DEX pool strictly by highest reported `reserve_in_usd` (`liquidity_usd`). If a mature token's highest-liquidity pool is newly deployed (for example, live wrapped `SOL` selecting a <30-day pool with high reported reserve), conservative pool-age gating fails closed and classifies the asset as `EXCLUDED` (`Not qualified`) rather than relaxing age checks. Eligibility-aware primary-pool selection is tracked as a post-hackathon engineering task in [`docs/POST_HACKATHON_TASKS.md`](docs/POST_HACKATHON_TASKS.md) so discovery and qualification rules remain unchanged during judging.
- **Active CoinGecko Solana Coverage Only:** Discovery covers active CoinGecko Solana listings (with primary pool metrics available via CoinGecko Onchain), not every newly deployed unindexed SPL token or every secondary liquidity pool.
- **Provider Credit Budgets:** Full catalog passes consume ~170+ CoinGecko requests per cycle; verify your plan's rate limits and adjust `SENTINEL_DAILY_REQUEST_BUDGET` / `SENTINEL_INTERVAL_SECONDS` accordingly.

---

## Additional Submission Documents

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Deep technical architecture, AI Research Insight pipeline & adapter specification
- [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) — 3-minute hackathon demo video script
- [`docs/HACKATHON_CHECKLIST.md`](docs/HACKATHON_CHECKLIST.md) — Official Superteam Earn submission verification checklist
- [`docs/POST_HACKATHON_TASKS.md`](docs/POST_HACKATHON_TASKS.md) — Post-hackathon engineering backlog (eligibility-aware primary-pool selection)
