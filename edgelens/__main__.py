"""EdgeLens CLI (read-only).
  python3 -m edgelens results            # fetch official Polymarket resolutions for recorded windows (cached)
  python3 -m edgelens backtest           # calibration + cross-venue + signal backtest -> data/backtest.json, data/backtest_report.md
  python3 -m edgelens scan [--watch S] [--record]   # live cross-venue scan (Kalshi, Jupiter Predict, Polymarket CLOB, Jupiter Perps)
  python3 -m edgelens serve [--port 8787]          # local web terminal
  python3 -m edgelens demo               # backtest summary + one live scan (what the demo video shows)"""
import argparse, json, os, sys, time
from . import DATA
def main(argv=None):
    ap = argparse.ArgumentParser(prog="edgelens"); sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("results"); sub.add_parser("backtest"); sub.add_parser("demo"); sub.add_parser("livestats")
    s = sub.add_parser("scan"); s.add_argument("--watch", type=float, default=0); s.add_argument("--record", action="store_true"); s.add_argument("--json", action="store_true")
    v = sub.add_parser("serve"); v.add_argument("--port", type=int, default=8787); v.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args(argv)
    if a.cmd == "results":
        from .pm_results import main as m; m()
    elif a.cmd == "backtest":
        from .backtest import run; from .report import render
        o = run(); open(os.path.join(DATA, "backtest_report.md"), "w").write(render(o)); print(render(o))
    elif a.cmd == "scan":
        from .scan import snapshot, fmt, record
        while True:
            snap = snapshot()
            print(json.dumps(snap, default=str) if a.json else fmt(snap), flush=True)
            if a.record: record(os.path.join(DATA, "live", time.strftime("scan_%Y%m%d.jsonl")), snap)
            if not a.watch: break
            time.sleep(a.watch); print()
    elif a.cmd == "serve":
        from .server import serve; serve(a.port, a.host)
    elif a.cmd == "demo":
        p = os.path.join(DATA, "backtest_report.md")
        if not os.path.exists(p):
            from .backtest import run; from .report import render; open(p, "w").write(render(run()))
        txt = open(p).read(); print(txt[:txt.find("Threshold sensitivity")])
        from .scan import snapshot, fmt; print(fmt(snapshot()))
    elif a.cmd == "livestats":
        import glob, statistics
        rows = [r for f in sorted(glob.glob(os.path.join(DATA, "live", "scan_*.jsonl"))) for l in open(f) for r in json.loads(l)["rows"]]
        jc = [abs(r["jup_vs_clob_mid"]) for r in rows if r.get("jup_vs_clob_mid") is not None]
        gk = [abs(r["gap_jp_minus_kalshi"]) for r in rows if r.get("gap_jp_minus_kalshi") is not None]
        sg = [s_ for r in rows for s_ in r.get("signals", [])]
        print(f"live rows: {len(rows)}")
        if jc: print(f"|Jupiter Predict mid - Polymarket CLOB mid|: mean {statistics.fmean(jc):.4f}, median {statistics.median(jc):.4f}, >2c in {sum(1 for x in jc if x > .02)/len(jc):.1%}")
        if gk: print(f"|Jupiter Predict mid - Kalshi mid| (same window): mean {statistics.fmean(gk):.4f}, median {statistics.median(gk):.4f}")
        print(f"paper signals logged: {len(sg)} (pm_leads_kalshi {sum(1 for x in sg if x['type']=='pm_leads_kalshi')}, apparent locks {sum(1 for x in sg if x['type']=='apparent_lock')})")
    else: ap.print_help()
if __name__ == "__main__": main()
