# Submission draft: Solana "Perps and Prediction Markets" hackathon (DRAFT, not submitted)

Submit at: https://hackathons.solana.com/hackathons/perps-and-prediction-markets/submit (sign in first; deadline Tue Dec 8, 2026, 4:00 PM ET; edits allowed until then).
Track: Main track ($50K, Solana Foundation). We are NOT entering the PREDICT pm-AMM bounty (it needs the pm-AMM at the core plus real on-chain traction).

## Project name
EdgeLens

## One-liner (tagline)
A read-only analytics terminal for prediction-market traders that tests whether cross-venue price gaps survive fees, fill delays and settlement differences.

Alternative (18 words): EdgeLens tests whether prediction-market price differences represent genuine opportunities or disappear under real-world execution and settlement conditions.

## Description (paste into the form)
Prediction-market traders increasingly see the same or similar 15-minute crypto markets on Kalshi, on Polymarket through Jupiter Predict on Solana, and on Solana-native Jupiter Forecast markets. Prices can differ, but a discrepancy is not automatically a profitable trade.

Traders need to know whether implied probabilities are genuinely misaligned, whether an apparent arbitrage survives execution delays and fees, and whether two venues will actually resolve the same window identically (they use different oracles — CF Benchmarks vs Chainlink — and sometimes they do not). Researchers checking the same questions are a secondary audience. EdgeLens is a local, read-only analytics terminal that answers them with data.

It collects public market data, compares implied probabilities across venues, evaluates settlement differences, and tests whether apparent opportunities survive realistic execution assumptions. It only raises a paper signal if the idea held up in a backtest against official results. It never connects to a wallet, holds private keys, signs transactions, or places orders. A unit test enforces that every network call is a public GET.

## Short form (three sentences, if the form is tight)
EdgeLens is a read-only analytics terminal for prediction-market traders comparing prices across Kalshi, Polymarket, and Solana's Jupiter ecosystem. It analyzes market accuracy, settlement differences, execution delays, and historical trading signals to distinguish apparent opportunities from discrepancies that survive realistic assumptions. Its backtesting has exposed substantial execution and settlement risks while identifying one preliminary directional hypothesis that warrants further paper-testing.

## How it works
1. Live scan: for the current 15-minute window of BTC, ETH, SOL and XRP it fetches Kalshi's book, Jupiter Predict's price for the same Polymarket window, the underlying Polymarket CLOB book, and Jupiter Perps borrow rates. Coinbase Exchange supplies a live spot mid and realized volatility (from about 30 one-minute candles) as inputs to an experimental fair-value model. The scanner prints mids, the cross-venue gap and paper signals. A web terminal (python3 -m edgelens serve) and a CLI (python3 -m edgelens scan) show it.
2. Backtest: it replays about 151,000 recorded top-of-book snapshots from Nov 20 to Dec 4, 2026 across 1,228 matched windows that have official results on both venues. It scores calibration (Brier, log-loss, reliability), measures how often the venues settle differently, tests cross-venue locks with a realistic fill delay, and tests directional signals with a train/test split, taker fees and a 3-6 second delayed fill. In the backtest the spot proxy is a Coinbase/Kraken/Bitstamp median already stored with the recordings.
3. Recorder: a read-only job logs one live scan per minute, building a history of Jupiter Predict quotes against Kalshi and the Polymarket book.

Jupiter Forecast is part of the ecosystem coverage: the reader lists currently tradable BisonFi up/down markets (title, side, close time, market PDA, outcome mint) via the Jupiter Prediction API. It does not retrieve prices, and Forecast is not included in live price comparisons, because there is no public price endpoint. Reading those AMM accounts over Solana RPC is the next step.

## Results
- Market accuracy: Polymarket (the book Jupiter Predict routes to) is more accurate 2-10 minutes before close (Brier 0.1055 vs Kalshi 0.1088 at 5 minutes). Kalshi is more accurate in the final minute (0.0608 vs 0.0695). Our experimental fair-value model performs worse than both markets.
- Settlement risk: 19 of 1,228 apparently identical windows (1.55%) settled differently across the two venues. All were nearly flat windows, with a move of 1.1 bps or less. Matching market labels and time windows does not guarantee the same economic outcome.
- Execution risk: 1,614 apparent cross-venue locks (simulated opportunities, not executed trades), costing under $0.99 per pair after fees, initially appeared to offer +2.85 cents per pair. After repricing 3-6 seconds later to simulate execution, only 17% remained locks, with an average result of -2.51 cents per pair.
- Directional hypothesis: When Kalshi's price was more than 2 cents cheaper than the Polymarket/Jupiter price after fees, 3-10 minutes before close, buying the cheaper side on Kalshi at the delayed price returned +12.4% on cost during the tuning period (Nov 20-28, 254 trades) and +12.8% during the untouched test period (Dec 2-4, 179 trades, t about 2.1). This is an out-of-sample result on a historical holdout, not live trading performance.

These results are preliminary research, not proof of a profitable trading edge. We tested 10 strategy/window combinations and 5 thresholds each, so some surviving results are expected by chance. The apparent edge sits in the smallest gaps and does not increase with gap size. The analysis uses top-of-book data, snapshots about 5 seconds apart, and a 15-day sample. Jupiter Predict's own fees are not modeled. The directional hypothesis needs more paper-testing.

## Why Solana
Jupiter Predict and Jupiter Forecast bring prediction markets into the Solana trading ecosystem, and Jupiter Perps sits next to them. Traders using those products need independent context to compare implied probabilities and to understand execution and settlement risk across venues.

EdgeLens provides that analytical layer through public Solana-ecosystem APIs and external market data. Its current implementation is an off-chain, read-only research terminal, not an on-chain trading protocol.

The next planned integration is reading Jupiter Forecast's on-chain AMM accounts through Solana RPC, so its prices can enter the cross-venue comparisons.

## Tech stack
Python 3 standard library only (no installs). Public GET APIs: Jupiter Prediction API (Predict prices; Forecast market listings only), Jupiter Perps API, Kalshi trade API v2, Polymarket Gamma and CLOB, and Coinbase Exchange (live spot mid and 1-minute candles for the model's volatility input). Experimental lognormal fair-value model with a 60-second averaging window; Brier, log-loss and reliability calibration; Kalshi and Polymarket taker fee models. Vanilla JS and SVG web UI. Unit tests include a read-only network guard.

## What was built during the hackathon, and what was reused
Built Dec 4 onward for this hackathon: the cross-venue calibration and backtest framework, the resolution-basis analysis, the delayed-fill lock analysis, the train/test signal study, the Jupiter Predict / Forecast / Perps readers, the live scanner, the web terminal, the recorder, the tests, the docs and the demo video.

Reused and disclosed: the historical order-book dataset recorded Nov 20–Dec 4 and the fair-value formula in edgelens/model.py, both from the author's earlier, separate paper-trading bot. They were not produced during the hackathon. Full disclosure is under "Data and provenance" in the README.

## Links (fill in before submitting)
- GitHub (public, MIT): https://github.com/maestro-maker/edgelens
- Pitch video (about 2 min, media/demo.mp4, upload to YouTube or Loom; the site allows up to 3 min): https://github.com/maestro-maker/edgelens/blob/main/media/demo.mp4
- Live demo: none (runs locally with one command)

## Team
Solo.
