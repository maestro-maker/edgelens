"""Render data/backtest.json as Markdown (data/backtest_report.md)."""
import json, os
from . import DATA
def pct(x): return "-" if x is None else f"{x*100:+.1f}%"
def render(o):
    d = o["data"]; L = [f"# EdgeLens backtest report", "", f"Generated {o['generated_et']}. Data: {d['kalshi_book_rows']:,} Kalshi + {d['pm_book_rows']:,} Polymarket "
        f"top-of-book snapshots, {d['matched_windows_both_resolved']:,} matched 15-minute windows (BTC/ETH/SOL/XRP) with official results on both venues, "
        f"closes {d['first_close_et']} to {d['last_close_et']} ET. {d['train_split']}.", ""]
    L += ["## 1. Calibration (Brier score, lower is better; same windows on both venues)", "", "| time to close | n | Kalshi | Polymarket | mean abs gap |", "|---|---|---|---|---|"]
    for t, v in o["head_to_head"].items():
        L.append(f"| {t}s | {v['n']} | {v['kalshi_brier']} | {v['polymarket_brier']} | {v['mean_abs_gap']} |")
    L += ["", "Expected calibration error (ECE) by source and time to close:", "", "| source | " + " | ".join(f"{t}s" for t in o["calibration"]["kalshi_mid"]) + " |", "|---|" + "---|" * len(o["calibration"]["kalshi_mid"])]
    for src, dd in o["calibration"].items():
        L.append(f"| {src} | " + " | ".join(f"{dd[t]['ece']:.3f} (n={dd[t]['n']})" if t in dd else "-" for t in o["calibration"]["kalshi_mid"]) + " |")
    b = o["resolution_basis"]
    L += ["", "## 2. Resolution basis risk", "", f"The 'same' window settled differently on Kalshi (CF Benchmarks BRTI 60s average) and Polymarket (Chainlink 60s TWAP) "
          f"in **{b['disagree']} of {b['windows']} windows ({b['rate']*100:.2f}%)**. Every one was a near-flat window: the Chainlink move was at most ~1.1 bps, versus a median 15-minute move of ~20 bps. A scanner can flag these windows in advance (|spot - strike| within a few bps near the close).", ""]
    a = o["cross_venue_arb"]["all"]
    L += ["## 3. Cross-venue 'arbitrage' is mostly a mirage", "",
          f"Buying YES on one venue and the opposite side on the other for < $0.99 after fees *appeared* in {a['markets']} market-directions, "
          f"with an average apparent edge of {a['apparent_edge_per_pair']*100:.2f}c per pair. Settled at the snapshot price it would have made {a['realized_pnl_per_pair']*100:+.2f}c "
          f"({a['both_legs_lost']} pairs lost both legs to resolution basis). But re-priced at the next snapshot 3-6s later, only "
          f"**{a['still_arb_after_delay_pct']*100:.0f}%** were still locks and the average became **{a['delayed_fill_pnl_per_pair']*100:+.2f}c per pair**.", ""]
    L += ["## 4. Directional signals (decide on a snapshot, fill at the next one 3-6s later, taker fees included)", "",
          "Threshold picked on train (Nov 20-28) by ROI with n>=30, then reported on test (Dec 2-4) untouched.", "",
          "| strategy | window | threshold | train n | train ROI | test n | test ROI | test win% | test t |", "|---|---|---|---|---|---|---|---|---|"]
    for k, v in o["strategies"].items():
        name, w = k.split(" | "); tr, te = v["train"] or {}, v["test"] or {}
        L.append(f"| {name} | {w} | {v['chosen_threshold']} | {tr.get('n','-')} | {pct(tr.get('roi_on_cost'))} | {te.get('n','-')} | {pct(te.get('roi_on_cost'))} | "
                 f"{'-' if te.get('win_rate') is None else f'{te['win_rate']*100:.0f}%'} | {te.get('t_stat','-')} |")
    g = o["strategies"]["pm_leads_kalshi | early(600-180s)"]["grid"]
    L += ["", "Threshold sensitivity, pm_leads_kalshi early (test, delayed fill):", "", "| threshold | n | ROI | t |", "|---|---|---|---|"]
    for th, v in g.items(): L.append(f"| {th} | {v['test'].get('n')} | {pct(v['test'].get('roi_on_cost'))} | {v['test'].get('t_stat')} |")
    L += ["", "Note: the edge sits in the smallest gaps and does not grow with the gap, so treat it as a promising hypothesis to keep paper-testing, not a proven edge.", "", "Caveats: 10 strategy/window cells x 5 thresholds were tried, so expect some survivors by luck; only `pm_leads_kalshi` early is consistent on both halves. "
          "Top-of-book only (median ~25-30 contracts), no queue/market impact, Polymarket fee model per published formula. Paper research, not trading advice."]
    return "\n".join(L) + "\n"
def main():
    o = json.load(open(os.path.join(DATA, "backtest.json")))
    open(os.path.join(DATA, "backtest_report.md"), "w").write(render(o)); print(render(o))
if __name__ == "__main__": main()
