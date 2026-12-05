# EdgeLens

**A cross-venue prediction-market edge scanner for Solana traders.** It compares Kalshi, Polymarket (as traded from a Solana wallet through **Jupiter Predict**), Solana-native **Jupiter Forecast** markets, and a settlement-aware fair-value model, and it backtests every signal against official resolutions before showing it.

> Read-only research tool. No wallet, no private keys, no signing, no orders. Every network call is a public HTTP GET (a unit test enforces this).

![EdgeLens terminal](media/terminal.png)

Demo video (about 2 min): [`media/demo.mp4`](media/demo.mp4). Script: [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md). Rebuild it with `python3 tools/make_demo_video.py` (needs ffmpeg, Pillow and headless Chrome; the web terminal must be running).

## Why

Fifteen-minute crypto up/down markets now trade on several venues at once: Kalshi, Polymarket (reachable on Solana via Jupiter Predict), and on-chain Solana outcome-token markets (Jupiter Forecast / BisonFi). Traders see the same question priced differently and assume there is free money. EdgeLens answers three questions with data:

1. **Which venue's price is the honest probability, and when?** (calibration and Brier score by time-to-close)
2. **Are cross-venue "arbs" real?** (apparent lock vs. the price you actually get a few seconds later, plus the risk that the two venues settle differently)
3. **Which signals survive out of sample, after fees and a realistic fill delay?**

## Key results (1,228 matched windows, Nov 20 – Dec 4 2026, BTC/ETH/SOL/XRP)

Full tables: [`data/backtest_report.md`](data/backtest_report.md).

| finding | number |
|---|---|
| Polymarket (Jupiter Predict's book) vs Kalshi Brier at 5 min to close | **0.1055 vs 0.1088**: Polymarket is sharper early |
| Same, in the last 60 s | **0.0608 Kalshi vs 0.0695 Polymarket**: Kalshi is sharper late |
| Windows where Kalshi and Polymarket settled *differently* | **19 / 1,228 (1.55%)**: all near-flat windows (≤1.1 bps move) |
| Apparent cross-venue locks (< $0.99 after fees) | 1,614 market-directions, **+2.85¢** apparent edge per pair |
| Same locks re-priced 3–6 s later | only **17%** still locks, **−2.51¢** per pair: the "arb" is a mirage |
| Best signal: *Polymarket leads Kalshi*, 180–600 s before close, gap > 2¢ after fees, filled at the next snapshot | train **+12.4%** ROI (n=254), test **+12.8%** (n=179, t≈2.1) |
| Our own fair-value model alone | does **not** beat the markets (worse Brier at every horizon; negative out-of-sample ROI) |

These are honest, paper-only results. Ten strategy/window cells and five thresholds were tried, the surviving edge sits in the smallest gaps and doesn't grow with the gap, and fills are top-of-book only. Treat it as a hypothesis worth paper-testing, not a proven edge.

## What it does

* **Backtest** (`python3 -m edgelens backtest`): replays ~151k recorded top-of-book snapshots against official results from both venues (Kalshi settlements; Polymarket via the public Gamma API, which also returns the Chainlink `priceToBeat`/`finalPrice`). It writes `data/backtest.json` and `data/backtest_report.md`.
* **Live scan** (`python3 -m edgelens scan`): for the current 15-minute window it reads the following, all as public reads:
  * Kalshi `KX{BTC,ETH,SOL,XRP}15M` books.
  * Jupiter Predict prices for the same Polymarket window (`api.jup.ag/prediction/v1`, keyless).
  * The underlying Polymarket CLOB book, to show any Jupiter-vs-CLOB quote difference.
  * Jupiter Forecast (BisonFi) live markets.
  * Jupiter Perps borrow rates and utilization (`perps-api.jup.ag`).
  * Coinbase spot and volatility for the fair-value model.

  It then prints mids, the cross-venue gap and paper signals. Apparent locks are tagged with their mirage risk.
* **Web terminal** (`python3 -m edgelens serve` → http://127.0.0.1:8787): headline cards, a live table refreshed every 15 s, a reliability diagram, a head-to-head Brier table and the signal backtest table.
* **Recorder** (`./record.sh`): one scan per minute to `data/live/`, building the first public history of Jupiter Predict quotes vs. Kalshi and the CLOB. Summarize it with `python3 -m edgelens livestats`.

## Run it

Python 3.10+ standard library only, with no installs.

```bash
python3 -m edgelens results    # (optional) refresh Polymarket official results cache -> data/pm_results.json
python3 -m edgelens backtest   # ~3 s
python3 -m edgelens scan       # one live snapshot (add --watch 15 to loop)
python3 -m edgelens serve      # web terminal on http://127.0.0.1:8787
python3 -m edgelens demo       # backtest summary + live scan (what the video shows)
python3 -m unittest discover -s tests
```

## Layout

```
edgelens/backtest.py    calibration, resolution-basis, cross-venue lock and signal backtests (train/test split, delayed fills)
edgelens/scan.py        live cross-venue snapshot + paper signals
edgelens/sources.py     public GET readers: Jupiter Predict, Jupiter Forecast, Jupiter Perps, Kalshi, Polymarket CLOB, Coinbase
edgelens/model.py       settlement-aware fair value (60 s averaging window), ported from an earlier paper bot
edgelens/fees.py        Kalshi and Polymarket taker fee models
edgelens/pm_results.py  official Polymarket resolutions for recorded windows
edgelens/server.py      tiny local web server;  web/index.html  the terminal UI
data/recorded/          recorded public books (Nov 20 - Dec 4) + Kalshi settlements;  data/pm_results.json
data/backtest.json, data/backtest_report.md   backtest outputs;  data/live/  live recordings
```

## Assumptions and limits

* Fees: Kalshi taker `ceil(0.07·C·p·(1−p))` to the cent. Polymarket taker `rate·p·(1−p)`, with rate 0.07 before Nov 21 00:00 UTC and 0.05 BTC / 0.01 other crypto after, per Polymarket's published schedule. Jupiter Predict may add its own fees on top, and those are not modeled.
* Snapshots are ~5–6 s apart and top-of-book only (median ~25–30 contracts). "Delayed fill" means the next recorded snapshot 3–6 s later.
* The model uses a Coinbase/Kraken/Bitstamp median as a spot proxy, shifted to each window's official open price.
* Jupiter Perps `market-stats` price looked cached/stale during testing, so the UI shows borrow rates and utilization rather than a perp-spot basis.
* Jupiter Forecast (BisonFi) markets are listed, but their prices are on-chain only (no public price endpoint), so they aren't in the gap math yet. Reading those AMM accounts over RPC is the next step.
* Kalshi is US-regulated; Polymarket international is geo-restricted for US users. This tool only reads public data and trades nothing.

## What was built during the hackathon

Built Dec 4 2026: everything in this repo, which covers the cross-venue backtest, resolution-basis analysis, the delayed-fill lock analysis, the signal train/test, the Jupiter Predict / Forecast / Perps readers, the live scanner, the web terminal, the recorder and the tests.

Pre-existing and reused (disclosed):
* The order-book recordings in `data/recorded/` came from a personal paper-trading recorder that ran Nov 20 – Dec 4.
* The fair-value formula in `edgelens/model.py` was ported unchanged from that bot.

## Data and provenance

Disclosure for judges and users:

* **Recorded market data (`data/recorded/`)**: the Kalshi and Polymarket top-of-book snapshots (Nov 20 - Dec 4, 2026) and Kalshi settlement records were captured by the author's **earlier, separate paper-trading bot** (a Kalshi 15-minute crypto prediction-market research bot written before this hackathon). They come from public, no-account API reads. They were copied here unmodified so the backtest is reproducible. They were **not** produced during the hackathon.
* **Pricing model (`edgelens/model.py`)**: the settlement-aware fair-value formula was **ported unchanged from that same earlier bot** (`pbot/model.py`). Its fee model and the Polymarket resolution lookups were rewritten or added here.
* **Built during the hackathon (Dec 4+)**: the cross-venue calibration and backtest framework, the resolution-basis analysis, the delayed-fill analysis, the train/test signal study, the Jupiter Predict / Forecast / Perps readers, the live scanner, the web terminal, the recorder, the tests and the docs.
* **Live recordings (`data/live/`)**: one scan per minute from the EdgeLens recorder, started Dec 4.
* **Official results**: Polymarket resolutions and Chainlink `priceToBeat`/`finalPrice` values come from Polymarket's public Gamma API (`data/pm_results.json`).
* **Open source / third parties**: Python standard library only. Data comes from the public APIs of Kalshi, Polymarket, Jupiter and Coinbase. Use of those APIs is subject to their terms.
* **No private data**: the repo contains no keys, tokens, wallets or personal data (checked with a secrets scan before publishing).

## License

MIT. See [LICENSE](LICENSE).
