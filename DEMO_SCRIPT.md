# EdgeLens: 2-minute demo video script

Record the screen at 1440×900. Before recording, run `python3 -m edgelens backtest` and `python3 -m edgelens serve`, and open http://127.0.0.1:8787.

| time | on screen | say |
|---|---|---|
| 0:00–0:15 | Terminal header + four headline cards | "This is EdgeLens. The same 15-minute crypto question trades on Kalshi, on Polymarket through Jupiter Predict on Solana, and on Solana-native Jupiter Forecast markets. EdgeLens tells you which price to trust and which 'free money' is fake." |
| 0:15–0:40 | Live scan table (point at Kalshi / Jupiter Predict / CLOB / model columns, gap, signals) | "Live, read-only: Kalshi's book, Jupiter Predict's quote for the same window, the Polymarket book it routes to, our fair-value model and Jupiter Perps borrow rates. The gap column is the cross-venue disagreement. Signals are paper only. There's no wallet and nothing gets signed." |
| 0:40–1:00 | "Apparent arb → after 3-6s delay" card, then the 1.55% card | "Across 1,228 matched windows we saw 1,614 apparent cross-venue locks worth 2.9 cents. Re-price them three to six seconds later, which is when a real bot fills, and only 17% survive. The average flips to minus 2.5 cents. And 1.55% of the time the two venues settle the *same* window differently, because Kalshi uses CF Benchmarks and Polymarket uses Chainlink. So the 'arb' carries basis risk too." |
| 1:00–1:20 | Reliability chart + Brier table | "Calibration: Polymarket, which Jupiter Predict users trade, is the sharper price from ten to two minutes out. Kalshi is sharper in the final minute. Our own model is worse than both, and we show that too." |
| 1:20–1:45 | Signal backtest table, highlight `pm_leads_kalshi` (consistent) | "Every signal is tuned on November 20 to 28 and tested on December 2 to 4, with fees and a delayed fill. One survives: when Kalshi lags the Polymarket/Jupiter price by more than 2 cents after fees, 3 to 10 minutes before close, it made about 12% on cost in both halves. It's a hypothesis to paper-test, not a promise." |
| 1:45–2:00 | Terminal: `python3 -m edgelens scan` output, then README | "It's all open source, standard-library Python, one command to run. Next up: reading Jupiter Forecast's on-chain AMM prices into the gap math, and alerts for Solana traders. Thanks!" |

Optional B-roll is `python3 -m edgelens demo` in a terminal, which prints the report summary plus one live scan.
