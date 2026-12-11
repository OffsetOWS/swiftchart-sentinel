# Official Hackathon Submission Verification Checklist

Verified directly against the live Superteam Earn listing on **6 December 2026**:
- **Listing:** [Long Tail: Trading & Financial Markets with Coingecko Data](https://superteam.fun/earn/listing/long-tail-trading-and-financial-markets-with-coingecko-data/)
- **Hackathon:** CoinGecko API × Superteam Solana *Long Tail* Hackathon (Build window: **1–15 Dec 2026**)
- **Submission Deadline:** **December 15, 2026, 23:59:59 UTC** (`validThrough: 2026-12-15T23:59:59.000Z`)
- **Winner Announcement:** December 22, 2026

---

## Mandatory Deliverables Audit

| # | Official Requirement | Status | Evidence / Notes |
| --- | --- | --- | --- |
| 1 | **Working live app / demo URL** | **PASS** | Live in production at `https://swiftchart.xyz` (centered **Sentinel** tab), verified via 900-second live production cutover gate, external health probes, and live browser inspection. |
| 2 | **Public GitHub repository (runnable by judges from README)** | **PASS** | Clean standalone public repository at `https://github.com/OffsetOWS/swiftchart-sentinel`. Zero proprietary strategy internals, zero private credentials, zero production databases. Independently validated from a clean checkout (**78/78** backend `pytest` tests, **25/25** frontend tests, `vite build`, `/health` smoke check, Gitleaks 0 leaks). |
| 3 | **README with setup steps** | **PASS** | `README.md` includes exact Python 3.12 + Node 20/22 install, test, and local run steps for both backend and frontend. |
| 4 | **Credential-free `.env.example`** | **PASS** | `.env.example` contains placeholder values only (`COINGECKO_API_KEY=your-coingecko-pro-api-key-here`, `SENTINEL_ADMISSION_ENABLED=false`), verified 0 leaks via Gitleaks. |
| 5 | **README: "How Coingecko API is used" section** | **PASS** | Exact heading included in `README.md` detailing `/coins/list?include_platform=true`, `/onchain/networks/solana/tokens/multi/{addresses}?include=top_pools`, `/pools/{pool}/info`, paginated `/ohlcv/{timeframe}`, `/coins/markets?category=usd-stablecoin`, rate spacing, caching, and credit budgets. |
| 6 | **README: "How Solana is used" section** | **PASS** | Exact heading included in `README.md` detailing canonical Base58 SPL mint identity, native-to-wrapped SOL mapping, Raydium/Meteora/Orca pool metrics, `$200K` primary-pool volume floor, 10/cycle candle rotation with 6h preservation, liquidity/concentration/honeypot checks, isolated shadow analysis, and spot-only Long boundary. |
| 7 | **README: 2–4 screenshots or GIFs** | **PASS** | 4 high-resolution production screenshots refreshed Dec 11, 2026 directly from the live Dec 10 `https://swiftchart.xyz` deployment (`docs/screenshots/01-sentinel-watchlist.png` through `04-swiftchart-crypto-scan.png`, including live `AI Research Insight`) and embedded in `README.md`. |
| 8 | **README: What was built from 1 Dec onwards (existing project rule)** | **PASS** | Explicit `"What was built from 1 Dec onwards"` section cleanly separating all Sentinel and shared post-signal AI Research modules built Dec 2–10, 2026 from pre-existing SwiftChart core components. |
| 9 | **CoinGecko API attribution wherever data is shown** | **PASS** | `"Data by CoinGecko API"` is displayed in live Sentinel list and detail views on `https://swiftchart.xyz` and prominently credited in `README.md`. |
| 10 | **Demo video up to 3 minutes (YouTube, Loom, or X; publicly viewable)** | **PENDING PUBLIC UPLOAD** | Cinematic SwiftChart motion design is complete and timed script is in `docs/DEMO_SCRIPT.md`. Final ≤3:00 video still needs public/unlisted upload (YouTube, Loom, or X) and URL attachment in `README.md` and Superteam Earn (no placeholder URL inserted). |

---

## Judging Criteria Alignment

| Criterion | How SwiftChart Sentinel Meets It |
| --- | --- |
| **Usefulness** | Solves real long-tail Solana noise/rug/thin-liquidity risk by gating ~6,900+ tokens behind a `$200K` primary-pool volume floor, unchanged `$2M/$500K/$100K` liquidity floors, sustained liquidity checks, continuous multi-timeframe candle verification, and isolated shadow strategy evaluation. |
| **CoinGecko data at work** | CoinGecko Pro + Onchain API drives the entire catalog, pool liquidity/volume/age, transaction telemetry, holder concentration, honeypot checks, USD stablecoin exclusion, and 1H/4H/1D OHLCV verification. |
| **Execution** | Live in production at `https://swiftchart.xyz` (passed 900s offline soak, 900s live production cutover gate, and 15-minute external probes) **and** runnable locally end-to-end from the public repo README (`78` backend + `25` frontend tests passing). |
| **Solana integration** | Canonical Base58 SPL mint deduplication, native-to-wrapped SOL mapping, Solana DEX primary-pool base/quote verification, holder/pool analytics, and spot-only Long boundary. |
| **Design & demo** | Monochrome terminal UX matching SwiftChart's 5-tab navigation (`Home / Scan / Sentinel / History / Account`), crisp dark/light modes, streamlined Sentinel asset detail with native `TradeLadder` and `AI Research Insight`, and cinematic motion design prepared for the ≤3:00 demo video. |
| **Track lens ("numbers right, risk visible")** | Separates market cap from FDV, never coerces missing values to zero, keeps `SENTINEL_ADMISSION_ENABLED=false`, refuses fabricated setups, and explains exact unmet qualification checks (e.g., `JUP` 1H/4H candle gaps) in plain language. |

---

## Prohibitions & Compliance Verification

- [x] **No leaked API keys:** Verified via Gitleaks across the entire staged public repository (0 leaks).
- [x] **No fabricated results or demo data presented as live:** Production bundles exclude dev fixtures; `Qualified` and `Setups` accurately report zero live qualified assets while automatic admission is disabled.
- [x] **No proprietary trading strategy exposed unnecessarily:** `backend/app/strategy/` and server-side private methodology knowledge files are completely excluded from the public hackathon repo and replaced by the clean `SpotStrategyAdapter` interface.
- [x] **Production safety & admission controls intact:** `https://swiftchart.xyz` and its backend services keep `SENTINEL_ADMISSION_ENABLED=false`, `LIVE_TRADING_ENABLED=false`, and `OPENROUTER_ALLOW_PAID_MODELS=false`.
- [x] **One project, one track:** Prepared strictly for `Long Tail: Trading & Financial Markets with Coingecko Data` only.

---

## Final Submission Steps (Deadline: Dec 15, 2026 23:59:59 UTC)

1. **Upload the completed ≤3:00 demo video** to YouTube, Loom, or X as a publicly viewable link and add the URL to `README.md`.
2. **Submit on Superteam Earn** at https://superteam.fun/earn/listing/long-tail-trading-and-financial-markets-with-coingecko-data/ with:
   - Live app URL: `https://swiftchart.xyz`
   - Public GitHub repo URL: `https://github.com/OffsetOWS/swiftchart-sentinel`
   - Public demo video URL (≤ 3:00)
   - Submission summary distinguishing existing SwiftChart features from Sentinel features built from December 1, 2026 onward.
