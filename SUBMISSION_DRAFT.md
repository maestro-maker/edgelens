# Submission draft: Solana "Perps and Prediction Markets" hackathon (DRAFT, not submitted)

Submit at: https://hackathons.solana.com/hackathons/perps-and-prediction-markets/submit (sign in first; deadline Tue Dec 8, 2026, 4:00 PM ET; edits allowed until then).
Track: Main track ($50K, Solana Foundation). We are NOT entering the PREDICT pm-AMM bounty (it needs the pm-AMM at the core plus real on-chain traction).

## Project name
EdgeLens

## One-liner
A read-only prediction-market terminal for Solana traders: it shows where Jupiter Predict, Kalshi and Solana-native markets disagree, and which of those gaps actually paid in a backtest.

## Description (paste into the form)
The same 15-minute crypto question now trades on Kalshi, on Polymarket through Jupiter Predict on Solana, and on Solana-native outcome-token markets (Jupiter Forecast). Prices often differ, and social media is full of "risk-free cross-venue arbitrage" claims. Traders cannot easily tell which price is the honest probability, whether an apparent arbitrage survives the seconds it takes to fill, or that the venues settle on different oracles (CF Benchmarks vs Chainlink) and sometimes resolve the same window differently.

EdgeLens is a local, read-only terminal that answers those questions with data. It reads live public prices from Kalshi, Jupiter Predict, the Polymarket order book, Jupiter Forecast and Jupiter Perps, adds a settlement-aware fair-value model, and shows the cross-venue gap per market. It only raises a paper signal if the idea held up in a backtest against official results. It never touches a wallet: no keys, no signing, no orders (a unit test enforces that every network call is a public GET).

## How it works
1. Live scan: for the current 15-minute window of BTC, ETH, SOL and XRP it fetches Kalshi's book, Jupiter Predict's price for the same Polymarket window, the underlying Polymarket CLOB book, and Jupiter Perps borrow rates, then prints mids, the gap and paper signals. A web terminal (python3 -m edgelens serve) and a CLI (python3 -m edgelens scan) show it.
2. Backtest: it replays about 151,000 recorded top-of-book snapshots from Nov 20 to Dec 4, 2026 across 1,228 matched windows that have official results on both venues. It scores calibration (Brier, log-loss, reliability), measures how often the venues settle differently, tests cross-venue locks with a realistic fill delay, and tests directional signals with a train/test split, taker fees and a 3-6 second delayed fill.
3. Recorder: a read-only job logs one live scan per minute, building a history of Jupiter Predict quotes against Kalshi and the Polymarket book.

## Results (honest version)
- Who is sharper: Polymarket (the book Jupiter Predict routes to) is the more accurate price 2-10 minutes before close (Brier 0.1055 vs Kalshi 0.1088 at 5 minutes). Kalshi is more accurate in the last minute (0.0608 vs 0.0695). Our own fair-value model is worse than both markets.
- Basis risk: 19 of 1,228 "identical" windows (1.55%) settled differently on the two venues. All were nearly flat windows (a move of 1.1 bps or less).
- The arbitrage mostly vanishes: 1,614 apparent cross-venue locks (cost under $0.99 after fees) looked like +2.85 cents per pair. Re-priced 3-6 seconds later, as a real fill would be, only 17% were still locks and the average was -2.51 cents per pair.
- One hypothesis survived: "Kalshi lags Polymarket." When Kalshi's price is more than 2 cents cheaper than the Polymarket/Jupiter price after fees, 3-10 minutes before close, buying the cheap side on Kalshi at the delayed price returned +12.4% on cost in the tuning period (Nov 20-28, 254 trades) and +12.8% in the untouched test period (Dec 2-4, 179 trades, t about 2.1).
- Caveats we want judges to see: this is a hypothesis to keep paper-testing, not a proven edge. We tried 10 strategy/window combinations and 5 thresholds each, so some survivors are expected by luck. The edge sits in the smallest gaps and does not grow with the gap. Data is top-of-book only, snapshots are about 5 seconds apart, and the sample is 15 days. Jupiter Predict's own fees are not modeled.

## Why Solana
Jupiter Predict and Jupiter Forecast put prediction markets inside Solana wallets, and Jupiter Perps sits next to them. Those traders lack neutral, cross-venue fair-value context. EdgeLens provides it using Solana-ecosystem APIs. Next step: read Jupiter Forecast's on-chain AMM accounts over Solana RPC so its prices enter the gap math (today it is listed but not priced, because there is no public price endpoint).

## Tech stack
Python 3 standard library only (no installs). Public GET APIs: Jupiter Prediction API (Predict and Forecast), Jupiter Perps API, Kalshi trade API v2, Polymarket Gamma and CLOB, Coinbase Exchange. Lognormal fair-value model with a 60-second averaging window; Brier, log-loss and reliability calibration; Kalshi and Polymarket taker fee models. Vanilla JS and SVG web UI. Unit tests including a read-only guard.

## What was built during the hackathon, and what was reused
Built Dec 4 onward for this hackathon: the cross-venue calibration and backtest framework, the resolution-basis analysis, the delayed-fill lock analysis, the train/test signal study, the Jupiter Predict / Forecast / Perps readers, the live scanner, the web terminal, the recorder, the tests, the docs and the demo video.
Reused and disclosed: the recorded Nov 20 - Dec 4 order-book data and the fair-value formula (edgelens/model.py) come from the author's earlier, separate paper-trading bot. See "Data and provenance" in the README.

## Links (fill in before submitting)
- GitHub (public, MIT): https://github.com/maestro-maker/edgelens
- Pitch video (about 2 min, media/demo.mp4, upload to YouTube or Loom; the site allows up to 3 min): https://github.com/maestro-maker/edgelens/blob/main/media/demo.mp4
- Live demo: none (runs locally with one command)

## Team
Solo.
