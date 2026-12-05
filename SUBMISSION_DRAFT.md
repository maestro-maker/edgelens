# Submission draft: Solana "Perps and Prediction Markets" hackathon (DRAFT, not submitted)

**Where:** https://hackathons.solana.com/hackathons/perps-and-prediction-markets → Register → Submit Project
**Deadline:** Tue Dec 8, 2026, 4:00 PM ET. Edits are allowed until then.
**Track:** Main track (Perps and Prediction Markets, $50K, judged by the Solana Foundation). Category: *Trading → terminals / Infrastructure → data and analytics*. We are not applying for the PREDICT pm-AMM bounty: it requires the pm-AMM as a core part of the product plus real on-chain traction.

**Project name:** EdgeLens

**One-liner:** A read-only, cross-venue prediction-market terminal for Solana traders. It shows where Jupiter Predict, Kalshi and Solana-native markets disagree, and which of those gaps actually paid in a backtest.

**Problem:** The same 15-minute crypto question now trades on Kalshi, on Polymarket via Jupiter Predict on Solana, and on Solana-native outcome-token markets (Jupiter Forecast). Prices often disagree, and X is full of "risk-free cross-venue arb" claims. Traders can't tell which price is the honest probability, whether an arb survives the seconds it takes to fill, or that the venues settle on different oracles (CF Benchmarks vs Chainlink) and occasionally resolve the same window differently.

**Solution:** EdgeLens pulls live public data from Kalshi, Jupiter Predict, the Polymarket CLOB, Jupiter Forecast and Jupiter Perps, plus a settlement-aware fair-value model. It shows the cross-venue gap per market and only raises signals that held up in a backtest against official resolutions:
* 1,228 matched windows, ~151k book snapshots, Nov 20 – Dec 4.
* Polymarket/Jupiter Predict is the sharper price 2–10 minutes out; Kalshi is sharper in the final minute.
* 1.55% of "identical" windows settle differently across venues.
* Apparent cross-venue locks (+2.9¢) turn into −2.5¢ once re-priced 3–6 s later.
* One signal held out of sample: "Polymarket leads Kalshi", gap > 2¢ after fees, 3–10 minutes before close, filled at the next snapshot. It returned +12.4% (train, n=254) and +12.8% (test, n=179) on cost.
* It has a local web terminal, a CLI and a recorder that is building the first public history of Jupiter Predict quotes vs the CLOB and Kalshi.

**Why Solana:**
* Jupiter Predict and Jupiter Forecast put prediction markets in Solana wallets, and Jupiter Perps sits beside them. EdgeLens gives those traders the cross-venue fair-value context they're missing.
* The next step is reading Jupiter Forecast's on-chain AMM state directly over Solana RPC.

**Tech:**
* Python 3 standard library only. Public GET APIs: `api.jup.ag/prediction/v1` (Jupiter Predict + Forecast), `perps-api.jup.ag`, Kalshi trade-api v2, Polymarket Gamma + CLOB, Coinbase Exchange.
* Settlement-aware lognormal fair-value model (60 s averaging window). Calibration via Brier, log-loss, ECE and reliability bins. Train/test split with delayed fills and taker fees.
* Vanilla JS/SVG web UI and unit tests, including a read-only guard (no keys, signing or order code).

**What we built during the hackathon:**
* Everything in the repo was built Dec 4–8: backtests, live multi-venue scanner, Jupiter integrations, web terminal, recorder and tests.
* Disclosed pre-existing pieces: the Nov 20 – Dec 4 order-book recordings came from a personal paper recorder, and the fair-value formula was ported from that bot.

**Links (to fill in):**
* GitHub: `https://github.com/<bless-account>/edgelens` (public repo, needed)
* Demo video: `<YouTube/Loom link>` (2 min, script in DEMO_SCRIPT.md)
* Live demo: none (runs locally; optional)

**Team:** bless (solo)
