# EdgeLens: 2-minute demo video script

Record the screen at 1440×900. Before recording, run `python3 -m edgelens backtest` and `python3 -m edgelens serve`, and open http://127.0.0.1:8787.

The generated video (`media/demo.mp4`, rebuilt with `python3 tools/make_demo_video.py`) follows this order: problem, product, the arbitrage vanishing, the directional hypothesis, then the engineering.

| time | on screen | say / caption |
|---|---|---|
| 0:00–0:12 | Title card | "This is EdgeLens, a read-only analytics terminal for prediction-market traders. The same 15-minute crypto question trades on Kalshi and, from a Solana wallet, on Polymarket through Jupiter Predict. Prices often differ. A gap is not automatically a trade: does it survive fees, a few seconds of delay, and different settlement oracles?" |
| 0:12–0:24 | What it does | "It pulls live public prices from Kalshi, Jupiter Predict, the Polymarket book and Jupiter Perps. Coinbase Exchange supplies spot and volatility for an experimental fair-value model. Jupiter Forecast markets are listed (name, close, on-chain addresses) but not priced yet, because there is no public price endpoint. No wallet, no keys, no signing, no orders. Every call is a public HTTP GET, and a unit test enforces that." |
| 0:24–0:52 | Live web table, then CLI scan | "Live, read-only: Kalshi, Jupiter Predict, the Polymarket book and the model, side by side. The gap column is the cross-venue disagreement. Signals are paper only." |
| 0:52–1:18 | Backtest lock table, then the 1.55% card | "Across 1,228 matched windows we saw 1,614 apparent (simulated) cross-venue locks worth 2.9 cents. Re-price them three to six seconds later, which is when a real fill would happen, and only 17% survive. The average flips to minus 2.5 cents. And 1.55% of the time the two venues settle the same window differently, because Kalshi uses CF Benchmarks and Polymarket uses Chainlink. So the 'arb' carries basis risk too." |
| 1:18–1:28 | Reliability chart + Brier table | "Calibration: Polymarket, which Jupiter Predict users trade, is the sharper implied probability from ten to two minutes out. Kalshi is sharper in the final minute. Our experimental model is worse than both, and we show that too." |
| 1:28–1:55 | Signal backtest table, then caveats card | "Every signal is tuned on November 20 to 28 and tested on December 2 to 4, with fees and a delayed fill. One out-of-sample research result: when Kalshi lags the Polymarket/Jupiter price by more than 2 cents after fees, 3 to 10 minutes before close, it made about 12% on cost in both halves (+12.4% train, +12.8% test, t about 2.1). This is a historical holdout, not live trading, and not a proven edge. It needs more paper-testing. Recordings and the fair-value formula come from the author's earlier paper bot, disclosed in the README." |
| 1:55–2:05 | Closing card | "It is a local, off-chain, read-only terminal. Open source, standard-library Python, one command to run. Public data only: no keys, no wallet, no orders. Next up: reading Jupiter Forecast's on-chain AMM prices into the gap math. Thanks." |

Optional B-roll is `python3 -m edgelens demo` in a terminal, which prints the report summary plus one live scan.
