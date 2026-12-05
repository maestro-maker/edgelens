# EdgeLens backtest report

Generated 2026-12-05 07:51:51 ET. Data: 72,979 Kalshi + 78,339 Polymarket top-of-book snapshots, 1,228 matched 15-minute windows (BTC/ETH/SOL/XRP) with official results on both venues, closes 2026-11-20 02:45 to 2026-12-04 19:00 ET. train = closes before 2026-12-01 ET (Nov 20-28 recordings), test = Dec 2-4.

## 1. Calibration (Brier score, lower is better; same windows on both venues)

| time to close | n | Kalshi | Polymarket | mean abs gap |
|---|---|---|---|---|
| 600s | 522 | 0.2108 | 0.2092 | 0.0178 |
| 300s | 556 | 0.1088 | 0.1055 | 0.0148 |
| 120s | 334 | 0.0703 | 0.0727 | 0.0154 |
| 60s | 201 | 0.0608 | 0.0695 | 0.0366 |
| 30s | 72 | 0.057 | 0.0618 | 0.0667 |
| 10s | 17 | 0.0299 | 0.1014 | 0.2493 |

Expected calibration error (ECE) by source and time to close:

| source | 10s | 30s | 60s | 120s | 300s | 600s |
|---|---|---|---|---|---|---|
| kalshi_mid | 0.033 (n=53) | 0.022 (n=141) | 0.037 (n=273) | 0.015 (n=396) | 0.039 (n=564) | 0.089 (n=527) |
| model_vs_kalshi | 0.095 (n=32) | 0.053 (n=81) | 0.072 (n=136) | 0.043 (n=195) | 0.051 (n=228) | 0.110 (n=257) |
| model_vs_polymarket | 0.130 (n=11) | 0.075 (n=43) | 0.070 (n=114) | 0.052 (n=175) | 0.048 (n=227) | 0.097 (n=261) |
| polymarket_mid | 0.120 (n=18) | 0.051 (n=74) | 0.052 (n=234) | 0.028 (n=356) | 0.047 (n=576) | 0.076 (n=558) |

## 2. Resolution basis risk

The 'same' window settled differently on Kalshi (CF Benchmarks BRTI 60s average) and Polymarket (Chainlink 60s TWAP) in **19 of 1228 windows (1.55%)**. Every one was a near-flat window: the Chainlink move was at most ~1.1 bps, versus a median 15-minute move of ~20 bps. A scanner can flag these windows in advance (|spot - strike| within a few bps near the close).

## 3. Cross-venue 'arbitrage' is mostly a mirage

Buying YES on one venue and the opposite side on the other for < $0.99 after fees *appeared* in 1614 market-directions, with an average apparent edge of 2.85c per pair. Settled at the snapshot price it would have made +2.85c (14 pairs lost both legs to resolution basis). But re-priced at the next snapshot 3-6s later, only **17%** were still locks and the average became **-2.51c per pair**.

## 4. Directional signals (decide on a snapshot, fill at the next one 3-6s later, taker fees included)

Threshold picked on train (Nov 20-28) by ROI with n>=30, then reported on test (Dec 2-4) untouched.

| strategy | window | threshold | train n | train ROI | test n | test ROI | test win% | test t |
|---|---|---|---|---|---|---|---|---|
| model_vs_kalshi | early(600-180s) | 0.06 | 120 | -2.5% | 38 | -16.7% | 34% | -0.95 |
| model_vs_kalshi | late(60-5s) | 0.02 | 42 | -5.0% | 9 | +3.7% | 44% | 0.11 |
| model_vs_polymarket | early(600-180s) | 0.1 | 38 | -5.2% | 7 | -50.1% | 14% | -0.95 |
| model_vs_polymarket | late(60-5s) | 0.04 | 35 | +7.6% | 7 | +91.6% | 57% | 1.89 |
| pm_leads_kalshi | early(600-180s) | 0.02 | 254 | +12.4% | 179 | +12.8% | 58% | 2.12 |
| pm_leads_kalshi | late(60-5s) | 0.02 | 60 | -9.2% | 18 | +35.7% | 44% | 1.35 |
| kalshi_leads_pm | early(600-180s) | 0.1 | 30 | +5.2% | 14 | -12.3% | 50% | -0.74 |
| kalshi_leads_pm | late(60-5s) | 0.08 | 36 | +38.8% | 13 | -2.7% | 69% | -0.15 |
| consensus_kalshi | early(600-180s) | 0.04 | 119 | +9.2% | 30 | -28.0% | 30% | -1.43 |
| consensus_kalshi | late(60-5s) | 0.02 | 38 | -17.5% | 8 | +4.2% | 38% | 0.09 |

Threshold sensitivity, pm_leads_kalshi early (test, delayed fill):

| threshold | n | ROI | t |
|---|---|---|---|
| 0.02 | 179 | +12.8% | 2.12 |
| 0.04 | 88 | +8.6% | 0.96 |
| 0.06 | 44 | -2.4% | -0.19 |
| 0.08 | 17 | +1.1% | 0.05 |
| 0.1 | 13 | -12.2% | -0.45 |

Note: the edge sits in the smallest gaps and does not grow with the gap, so treat it as a promising hypothesis to keep paper-testing, not a proven edge.

Caveats: 10 strategy/window cells x 5 thresholds were tried, so expect some survivors by luck; only `pm_leads_kalshi` early is consistent on both halves. Top-of-book only (median ~25-30 contracts), no queue/market impact, Polymarket fee model per published formula. Paper research, not trading advice.
