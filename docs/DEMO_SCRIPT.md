# SwiftChart Sentinel — 3-Minute Hackathon Demo Video Script

- **Target Track:** *Long Tail: Trading & Financial Markets with Coingecko Data*
- **Total Runtime:** **2 minutes 50 seconds – 2 minutes 58 seconds** (strictly under the 3:00 limit)
- **Recording Setup:** 1440×900 dark-mode desktop browser on live **https://swiftchart.xyz** (no dev fixtures, no demo coins, no fake trades, no private credentials or emails visible on screen).
- **Platform:** Upload to YouTube (Unlisted/Public), Loom, or X — verify link is viewable by anyone without sign-in.

---

## Segment 1 — The Problem & Sentinel's Differentiation (0:00 – 0:35)

**Visual:**
- Start on `https://swiftchart.xyz` landing page (*"Crypto signals from a scanner that would rather skip a trade than force one."*).
- Click **"Look around first"** to enter `/app/home`, briefly showing the live 5-tab Crypto terminal (`Home`, `Scan`, centered **`Sentinel`**, `History`, `Account`).
- Click the centered **`Sentinel`** tab (`/app/sentinel?market=crypto`).

**Narration (~85 words):**
> "Long-tail Solana markets don't need another token screener—they need risk-first opportunity qualification. Thousands of tokens trade on Solana DEXes every day, most with thin pools, brief volume spikes, broken candle histories, or duplicate tickers across unrelated mints.
>
> This is **SwiftChart Sentinel**, a Solana trading intelligence and opportunity qualification platform built from December 2nd onward inside our live Crypto terminal at **swiftchart.xyz**, powered by the CoinGecko Pro API. Sentinel's rule is simple: **an asset has to earn the right to be analyzed.** Before any technical setup can appear, every Solana token must pass a strict, data-verified qualification engine."

---

## Segment 2 — CoinGecko Full-Catalog Discovery & Local Search (0:35 – 1:15)

**Visual:**
- Show the **`Qualified`** tab (`No qualified assets right now` — call this out proudly as real risk discipline!), then click **`Watchlist`** showing ~70+ live Solana tokens (`PUMP`, `WIF`, `FARTCOIN`, `RAY`, `JITOSOL`, `POPCAT`, `MEW`, `ZEC`, `JUP`) with live CoinGecko prices and 24h changes.
- Type **`SOL`** or **`WIF`** in the Sentinel search bar, showing instant results (`WIF — Watchlist`, `JITOSOL — Watchlist`, `JUP — Watchlist`) and the **"Data by CoinGecko API"** attribution link at the bottom.

**Narration (~95 words):**
> "Under the hood, Sentinel pulls CoinGecko's entire active Solana catalog—nearly 7,000 SPL mints—not just a top-20 trending page. Every token is keyed strictly by its canonical Solana mint address, with native SOL mapped explicitly to its wrapped pool identity and USD stablecoins automatically excluded.
>
> Every mint is enriched in 50-token batches through CoinGecko's Solana Onchain API with top DEX pool data. Right now, our `Qualified` tab accurately shows zero assets—we never invent setups to make a screen look busy. Instead, tokens clearing our **$200,000 primary-pool 24-hour volume floor** alongside liquidity, market cap, and pool-age gates appear on the `Watchlist`, and search runs locally across the entire catalog with zero upstream API cost per keystroke."

---

## Segment 3 — Qualification Engine, Live Solana Risk Metrics & Plain-Language Explanations (1:15 – 2:05)

**Visual:**
- Click **`JUP` (Jupiter)** from the search results to open its live asset intelligence page (`Solana · Spot · Qualification pending`).
- Pause clearly on the 9 live **Market overview** metric cards (`Market capitalization $704M`, `FDV $1.46B`, `Available liquidity $1.45M`, `24h volume $1.947M`, `Pool age 992d`, `24h transactions 2.43K`, `Holders 825K`, `Top 10 holders 64.68%`, `Reported total reserve $3.08M`).
- Scroll briefly to show **Liquidity pools** (Meteora `JUP / SOL` pool reserve/volume breakdown), then click the **`Technical Analysis`** tab to show the deterministic plain-language qualification explanation (*"Requirements still unmet: 1H candles have gaps; 4H candles have gaps"*).

**Narration (~120 words):**
> "Let's inspect **Jupiter (`JUP`)** live. On the Overview tab, Sentinel separates circulating market cap from FDV and exposes primary-pool liquidity, 24-hour volume, 992 days of pool age, transaction activity, holder count, top-10 concentration, and liquidity pools—all driven directly by CoinGecko's Solana on-chain and pool endpoints.
>
> Now watch what makes Sentinel different when we switch to **Technical Analysis**. Even though JUP clears market cap, liquidity, pool age, and our $200,000 volume floor, Sentinel does **not** force a trade signal. Instead, it fetches 260 completed 1-hour bars, 260 4-hour bars, and 220 daily bars from CoinGecko's OHLCV endpoint—detects real gaps in the 1H and 4H candle history—and explains in plain language exactly why qualification is still pending."

---

## Segment 4 — Technical Analysis Boundary, Risk Management & Production Architecture (2:05 – 2:55)

**Visual:**
- Briefly click the **`Scan`** tab (`/app/scan?market=crypto`) to show SwiftChart's live Crypto setups (`4H · Retest pending`, explicit entry zones and `R/R` ratios—the same strict Long-only technical structure Sentinel's adapter plugs into once an asset qualifies).
- Optional 10-second split or terminal glance at the public GitHub repository README + architecture diagram (showing `SpotStrategyAdapter`, SQLite WAL store, `SENTINEL_ADMISSION_ENABLED=false`, and passing `pytest` + `npm test`).

**Narration (~115 words):**
> "Risk management is enforced at every layer. Sentinel checks prior pool observations to block assets suffering 50% liquidity drops, rejects price divergence above 5%, blocks provider-reported honeypots, assesses 10 candidates per cycle while preserving valid candle checks within a 6-hour freshness window, and suspends stale snapshots after two hours.
>
> While public admission remains disabled, Sentinel continuously runs **isolated shadow technical analysis** to evaluate genuine opportunities internally without publishing unvalidated trades. Only when an asset clears every metric and candle gate—and public admission is explicitly enabled—can it cross our **spot-only `SpotStrategyAdapter`** boundary into **Long, READY, TRADE** setups with defined entry zones, invalidation stops, and risk-reward ratios—never shorts, never unvetted alerts, and never automated wallet execution.
>
> The full Sentinel backend, CoinGecko provider, qualification engine, SQLite WAL cache, and React UI are open-source and runnable end-to-end from our GitHub README, and live right now at **swiftchart.xyz**. Thanks for watching."

---

## Pre-Recording Verification Checklist
- [ ] Browser zoomed cleanly at 100%, 1440×900 or 1920×1080, dark mode, no bookmarks bar or personal tabs visible.
- [ ] Logged out (no personal email or private saved-trade PII on screen).
- [ ] Confirm live `https://swiftchart.xyz/app/sentinel?market=crypto` Watchlist and `JUP` asset detail load cleanly before hitting Record.
- [ ] Confirm `"Data by CoinGecko API"` is clearly visible during the Sentinel section.
- [ ] Keep total video duration **≤ 2:58** (strict 3:00 cap).
- [ ] Verify the uploaded video link opens in an incognito window without login.
