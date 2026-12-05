"""Live cross-venue scan (read-only). One snapshot -> list of per-asset rows with fair values, gaps and paper signals.
Signal rules come from the backtest (data/backtest.json); nothing is ever traded."""
import json, os, time, statistics
from concurrent.futures import ThreadPoolExecutor
from . import DATA
from .sources import ASSETS, jupiter_predict_15m, jupiter_forecast_listing, jupiter_perps, kalshi_15m, polymarket_clob, coinbase_spot_and_sigma
from .model import prob_up
from .fees import kalshi_fee_pc, pm_fee_pc
DEC = {"BTC": 2, "ETH": 2, "SOL": 4, "XRP": 4}
SIGNAL_TH = 0.02          # pm_leads_kalshi threshold chosen on train data (see backtest)
SIGNAL_TAU = (180, 600)   # only in this time-to-close band
def _safe(f, *a):
    try: return f(*a)
    except Exception as e: return {"error": str(e)[:100]}
def snapshot(include_forecast=True):
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        fk = ex.submit(_safe, kalshi_15m); fp = ex.submit(_safe, jupiter_perps)
        fs = {a: ex.submit(_safe, coinbase_spot_and_sigma, a) for a in ASSETS}
        jp = _safe(jupiter_predict_15m)
        fc = {a: ex.submit(_safe, polymarket_clob, v["slug"]) for a, v in jp.items() if isinstance(v, dict) and "slug" in v}
        bison = _safe(jupiter_forecast_listing) if include_forecast else []
        K, PERP = fk.result(), fp.result()
        SP = {a: f.result() for a, f in fs.items()}; CL = {a: f.result() for a, f in fc.items()}
    now = time.time(); rows = []
    for a in ASSETS:
        k = K.get(a) if isinstance(K, dict) else None; j = jp.get(a) if isinstance(jp, dict) else None
        cl = CL.get(a) or {}; sp = SP.get(a); pp = PERP.get(a) if isinstance(PERP, dict) else None
        r = {"asset": a, "kalshi": k, "jup_predict": j, "pm_clob": cl, "jup_perps": pp}
        S, sig = (sp if isinstance(sp, tuple) else (None, None))
        r["spot"] = S; r["sigma_per_s"] = sig
        if pp and "mark" in pp and S: r["perp_basis_bps"] = round((pp["mark"] / S - 1) * 1e4, 1)
        same_window = bool(k and j and "close_ts" in k and abs(k["close_ts"] - j["close_ts"]) < 5)
        r["same_window"] = same_window
        if k and "close_ts" in k:
            tau = k["close_ts"] - now; r["tau_s"] = round(tau)
            if k.get("yes_ask") is not None and k.get("no_ask") is not None: r["k_mid"] = round((k["yes_ask"] + 1 - k["no_ask"]) / 2, 4)
            if S and k.get("strike"):
                p = prob_up(S, float(k["strike"]), tau, sig, None, 0, 0.0, DEC[a]); r["model_p_up"] = round(p, 4) if p is not None else None
        if j and j.get("up_bid") and j.get("up_ask"): r["jp_mid"] = round((j["up_bid"] + j["up_ask"]) / 2, 4)
        if cl.get("up_bid") and cl.get("up_ask"):
            r["clob_mid"] = round((cl["up_bid"] + cl["up_ask"]) / 2, 4)
            if r.get("jp_mid") is not None: r["jup_vs_clob_mid"] = round(r["jp_mid"] - r["clob_mid"], 4)
        sigs = []
        if same_window and r.get("jp_mid") is not None and r.get("k_mid") is not None:
            gap = r["jp_mid"] - r["k_mid"]; r["gap_jp_minus_kalshi"] = round(gap, 4)
            ya, na = k.get("yes_ask"), k.get("no_ask")
            ua, ub = j["up_ask"], j["up_bid"]
            # apparent cross-venue lock (shown, but flagged: backtest says it mostly vanishes within seconds)
            if ya is not None and ub:
                c = ya + kalshi_fee_pc(ya) + (1 - ub) + pm_fee_pc(1 - ub, a, now)
                if c < 0.99: sigs.append({"type": "apparent_lock", "legs": "Kalshi YES + Jupiter Predict DOWN", "cost": round(c, 4),
                                          "note": "mirage risk: in backtest only 17% survived 3-6s; 1.5% of windows settle differently"})
            if na is not None and ua:
                c = na + kalshi_fee_pc(na) + ua + pm_fee_pc(ua, a, now)
                if c < 0.99: sigs.append({"type": "apparent_lock", "legs": "Kalshi NO + Jupiter Predict UP", "cost": round(c, 4),
                                          "note": "mirage risk: in backtest only 17% survived 3-6s; 1.5% of windows settle differently"})
            tau = r.get("tau_s", 0)
            if SIGNAL_TAU[0] <= tau <= SIGNAL_TAU[1]:
                pm = r["jp_mid"]
                if ya is not None and pm - ya - kalshi_fee_pc(ya) > SIGNAL_TH:
                    sigs.append({"type": "pm_leads_kalshi", "action": "PAPER: Kalshi YES looks cheap vs Polymarket/Jupiter consensus", "edge": round(pm - ya - kalshi_fee_pc(ya), 4)})
                elif na is not None and (1 - pm) - na - kalshi_fee_pc(na) > SIGNAL_TH:
                    sigs.append({"type": "pm_leads_kalshi", "action": "PAPER: Kalshi NO looks cheap vs Polymarket/Jupiter consensus", "edge": round((1 - pm) - na - kalshi_fee_pc(na), 4)})
        r["signals"] = sigs; rows.append(r)
    return {"ts": now, "time_et": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)) + " ET", "latency_s": round(time.time() - t0, 1),
            "rows": rows, "jupiter_forecast_live": bison if isinstance(bison, list) else [], "errors": {k: v for k, v in
            {"kalshi": K, "jup_predict": jp, "perps": PERP}.items() if isinstance(v, dict) and "error" in v}}
def fmt(snap):
    L = [f"EdgeLens live scan  {snap['time_et']}  (fetched in {snap['latency_s']}s, read-only)", ""]
    h = f"{'asset':5} {'t-close':>7} {'Kalshi':>7} {'JupPred':>7} {'CLOB':>6} {'model':>6} {'gap':>6} {'perp bps':>8}  signals"
    L += [h, "-" * len(h)]
    f = lambda x, d=3: "  -   " if x is None else f"{x:.{d}f}"
    for r in snap["rows"]:
        s = "; ".join((x.get("action") or f"{x['type']} {x['legs']} @{x['cost']}") for x in r["signals"]) or ""
        L.append(f"{r['asset']:5} {str(r.get('tau_s','-')):>7} {f(r.get('k_mid')):>7} {f(r.get('jp_mid')):>7} {f(r.get('clob_mid')):>6} "
                 f"{f(r.get('model_p_up')):>6} {f(r.get('gap_jp_minus_kalshi')):>6} {str(r.get('perp_basis_bps','-')):>8}  {s}")
    L.append(""); L.append(f"Jupiter Forecast (Solana-native) live up/down markets: {len(snap['jupiter_forecast_live'])}")
    if snap["errors"]: L.append(f"errors: {snap['errors']}")
    return "\n".join(L)
def record(path, snap):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as fh: fh.write(json.dumps(snap, default=str) + "\n")
