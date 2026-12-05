"""Offline backtest on recorded order books (Kalshi KX*15M + Polymarket *-updown-15m, Nov 20 - Dec 4 2026).
Outputs data/backtest.json and data/backtest_report.md.
  1. Calibration: is each venue's mid (and our model) an honest probability? Brier / log-loss / reliability by time-to-close.
  2. Resolution basis: how often do 'the same' Kalshi and Polymarket windows settle differently (CF BRTI vs Chainlink)?
  3. Cross-venue 'arbitrage' (buy YES on one venue + DOWN on the other < $1 after fees): apparent vs realized.
  4. Directional edge signals (model vs market, venue vs venue), thresholds tuned on Nov 20-28 and tested on Dec 2-4."""
import bisect, csv, glob, gzip, json, math, os, statistics, sys, time, collections
os.environ["TZ"] = "America/New_York"; time.tzset()
from . import BOOKS, SETTLEMENTS, DATA
from .model import prob_up
from .fees import kalshi_fee_pc, pm_fee_pc
DEC = {"BTC": 2, "ETH": 2, "SOL": 4, "XRP": 4}
TAUS = [600, 300, 120, 60, 30, 10]
SPLIT_TS = time.mktime(time.strptime("2026-12-01 00:00:00", "%Y-%m-%d %H:%M:%S"))  # train < split <= test
CLIP = lambda p: min(max(p, 1e-4), 1 - 1e-4)

def load_settlements():
    out = {}
    for r in csv.DictReader(open(SETTLEMENTS)):
        if r["official_result"] not in ("yes", "no") or not r["strike"]: continue
        close = time.mktime(time.strptime(r["close_et"], "%Y-%m-%d %H:%M:%S"))
        out[r["ticker"]] = {"asset": r["asset"], "close": close, "y": 1 if r["official_result"] == "yes" else 0,
                            "strike": float(r["strike"]), "err_usd": float(r["err_usd"] or 0)}
    return out

def load_books():
    K, P = collections.defaultdict(list), collections.defaultdict(list)
    pm_meta, idx = {}, collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(BOOKS, "kalshi_*.jsonl.gz"))):
        for l in gzip.open(f):
            d = json.loads(l)
            if not d.get("yes_asks") or not d.get("no_asks"): continue
            (ya, yas), (na, nas) = d["yes_asks"][0], d["no_asks"][0]
            K[d["ticker"]].append((d["ts"], ya, yas, na, nas))
    for f in sorted(glob.glob(os.path.join(BOOKS, "pm_*.jsonl.gz"))):
        for l in gzip.open(f):
            d = json.loads(l)
            pm_meta[d["slug"]] = (d["asset"], d["close_ts"])
            if d.get("proxy_index"): idx[d["asset"]].append((d["ts"], d["proxy_index"]))
            if not d.get("up_bids") or not d.get("up_asks"): continue
            (ub, ubs), (ua, uas) = d["up_bids"][0], d["up_asks"][0]
            P[d["slug"]].append((d["ts"], ub, ubs, ua, uas))
    for v in list(K.values()) + list(P.values()): v.sort()
    for a in idx: idx[a].sort()
    return K, P, pm_meta, idx

class Index:
    """Spot proxy (median of Coinbase/Kraken/Bitstamp, ~5s) recorded alongside the books."""
    def __init__(self, series):
        self.s = series; self.t = {a: [x[0] for x in v] for a, v in series.items()}
    def window(self, a, t0, t1):
        t = self.t[a]; i, j = bisect.bisect_left(t, t0), bisect.bisect_right(t, t1)
        return [p for _, p in self.s[a][i:j]]
    def at(self, a, ts, stale=15):
        t = self.t[a]; i = bisect.bisect_right(t, ts) - 1
        return self.s[a][i][1] if i >= 0 and ts - t[i] <= stale else None
    def sigma(self, a, ts, look=600):
        t = self.t[a]; i, j = bisect.bisect_left(t, ts - look), bisect.bisect_right(t, ts)
        pts = self.s[a][i:j]
        r = [(math.log(pts[k][1] / pts[k - 1][1]), pts[k][0] - pts[k - 1][0]) for k in range(1, len(pts)) if pts[k][0] > pts[k - 1][0]]
        if len(r) < 20: return None
        var = sum(x * x for x, _ in r) / sum(dt for _, dt in r)
        return max(math.sqrt(var), 2e-5)

def last_before(rows, ts, stale=15):
    i = bisect.bisect_right(rows, (ts, 9e9)) - 1
    return rows[i] if i >= 0 and ts - rows[i][0] <= stale else None

def model_p(ix, a, ts, close, K, proxy_err):
    """Basis-corrected fair value: shift the proxy so its 60s average before window open equals the official open price K."""
    open_ = close - 900
    w = ix.window(a, open_ - 60, open_)
    S, sig = ix.at(a, ts), ix.sigma(a, ts)
    if not w or S is None or sig is None: return None
    basis = K - statistics.fmean(w)
    tau = close - ts
    known = [p + basis for p in ix.window(a, close - 60, ts)] if tau < 60 else []
    return prob_up(S + basis, K, tau, sig, statistics.fmean(known) if known else None, len(known), proxy_err, DEC.get(a))

def scores(pairs):
    if not pairs: return None
    n = len(pairs)
    brier = sum((p - y) ** 2 for p, y in pairs) / n
    ll = -sum(y * math.log(CLIP(p)) + (1 - y) * math.log(1 - CLIP(p)) for p, y in pairs) / n
    bins = [[0, 0.0, 0] for _ in range(10)]
    for p, y in pairs:
        b = bins[min(int(p * 10), 9)]; b[0] += 1; b[1] += p; b[2] += y
    rel = [{"bin": f"{i/10:.1f}-{(i+1)/10:.1f}", "n": b[0], "avg_p": round(b[1] / b[0], 4), "hit": round(b[2] / b[0], 4)} for i, b in enumerate(bins) if b[0]]
    ece = sum(r["n"] * abs(r["avg_p"] - r["hit"]) for r in rel) / n
    return {"n": n, "brier": round(brier, 4), "logloss": round(ll, 4), "ece": round(ece, 4), "reliability": rel}

def run():
    t0 = time.time()
    st = load_settlements(); K, P, pm_meta, idxs = load_books(); ix = Index(idxs)
    pmres = json.load(open(os.path.join(DATA, "pm_results.json")))
    perr = collections.defaultdict(list)
    for m in st.values(): perr[m["asset"]].append(m["err_usd"])
    proxy_err = {a: math.sqrt(statistics.fmean([e * e for e in v])) for a, v in perr.items()}
    by_window = {(a, c): s for s, (a, c) in pm_meta.items()}
    # ---------- match windows ----------
    matched = []
    for tk, m in st.items():
        if tk not in K: continue
        slug = by_window.get((m["asset"], int(m["close"])))
        pr = pmres.get(slug, {}) if slug else {}
        matched.append({"ticker": tk, "slug": slug if slug in P else None, "asset": m["asset"], "close": m["close"], "y_k": m["y"],
                        "strike": m["strike"], "y_pm": {"up": 1, "down": 0}.get(pr.get("result")), "ptb": pr.get("price_to_beat")})
    # ---------- 1. calibration ----------
    cal = collections.defaultdict(list); snaps = []
    for mm in matched:
        a, close = mm["asset"], mm["close"]
        for tau in TAUS:
            ts = close - tau
            kr = last_before(K[mm["ticker"]], ts)
            row = {"ticker": mm["ticker"], "tau": tau}
            if kr:
                kmid = (kr[1] + (1 - kr[3])) / 2; row["k_mid"] = kmid
                cal[("kalshi_mid", tau)].append((kmid, mm["y_k"]))
                mp = model_p(ix, a, ts, close, mm["strike"], proxy_err.get(a, 0))
                if mp is not None: cal[("model_vs_kalshi", tau)].append((mp, mm["y_k"])); row["model_k"] = mp
            if mm["slug"] and mm["y_pm"] is not None:
                pr_ = last_before(P[mm["slug"]], ts)
                if pr_:
                    pmid = (pr_[1] + pr_[3]) / 2; row["pm_mid"] = pmid
                    cal[("polymarket_mid", tau)].append((pmid, mm["y_pm"]))
                    if mm["ptb"]:
                        mp = model_p(ix, a, ts, close, mm["ptb"], proxy_err.get(a, 0))
                        if mp is not None: cal[("model_vs_polymarket", tau)].append((mp, mm["y_pm"]))
            snaps.append(row)
    calibration = {}
    for (src, tau), pairs in sorted(cal.items()):
        calibration.setdefault(src, {})[str(tau)] = scores(pairs)
    # Head-to-head on the SAME windows where both venues are quoted (fair comparison)
    h2h = {}
    for tau in TAUS:
        both = [(mm, last_before(K[mm["ticker"]], mm["close"] - tau), last_before(P[mm["slug"]], mm["close"] - tau))
                for mm in matched if mm["slug"] and mm["y_pm"] is not None]
        both = [(mm, kr, pr_) for mm, kr, pr_ in both if kr and pr_]
        h2h[str(tau)] = {"n": len(both),
                         "kalshi_brier": round(statistics.fmean([((k[1] + 1 - k[3]) / 2 - mm["y_k"]) ** 2 for mm, k, _ in both]), 4) if both else None,
                         "polymarket_brier": round(statistics.fmean([((p[1] + p[3]) / 2 - mm["y_pm"]) ** 2 for mm, _, p in both]), 4) if both else None,
                         "mean_abs_gap": round(statistics.fmean([abs((k[1] + 1 - k[3]) / 2 - (p[1] + p[3]) / 2) for mm, k, p in both]), 4) if both else None}
    # ---------- 2. resolution basis ----------
    res_pairs = [mm for mm in matched if mm["slug"] and mm["y_pm"] is not None]
    disagree = [mm for mm in res_pairs if mm["y_k"] != mm["y_pm"]]
    basis = {"windows": len(res_pairs), "disagree": len(disagree), "rate": round(len(disagree) / max(1, len(res_pairs)), 4),
             "by_asset": {a: {"n": sum(1 for m in res_pairs if m["asset"] == a), "disagree": sum(1 for m in disagree if m["asset"] == a)} for a in DEC},
             "examples": [{"ticker": m["ticker"], "slug": m["slug"], "kalshi": "yes" if m["y_k"] else "no", "polymarket": "up" if m["y_pm"] else "down",
                           "kalshi_strike": m["strike"], "pm_price_to_beat": m["ptb"]} for m in disagree[:8]]}
    # ---------- 3 & 4. scan aligned book pairs ----------
    arb = {"A_kyes_pmdown": [], "B_kno_pmup": []}
    sig_rows = []   # candidate directional entries, evaluated later per threshold
    for mm in res_pairs:
        if not mm["slug"]: continue
        a, close, kr_all, pr_all = mm["asset"], mm["close"], K[mm["ticker"]], P[mm["slug"]]
        pts = [r[0] for r in pr_all]
        seenA = seenB = None
        for ki, kr in enumerate(kr_all):
            ts = kr[0]; tau = close - ts
            if tau < 5 or tau > 870: continue
            j = bisect.bisect_right(pts, ts) - 1
            if j < 0 or ts - pts[j] > 6: continue
            pr_ = pr_all[j]
            _, ya, yas, na, nas = kr; _, ub, ubs, ua, uas = pr_
            pdown = round(1 - ub, 4)
            cA = ya + kalshi_fee_pc(ya) + pdown + pm_fee_pc(pdown, a, ts)
            cB = na + kalshi_fee_pc(na) + ua + pm_fee_pc(ua, a, ts)
            if cA < 0.99 and seenA is None:
                seenA = {"ticker": mm["ticker"], "tau": round(tau), "cost": round(cA, 4), "qty": min(yas, ubs), "payout": mm["y_k"] + (1 - mm["y_pm"]), "ts": ts}
            if cB < 0.99 and seenB is None:
                seenB = {"ticker": mm["ticker"], "tau": round(tau), "cost": round(cB, 4), "qty": min(nas, uas), "payout": (1 - mm["y_k"]) + mm["y_pm"], "ts": ts}
            if int(tau) % 15 < 3 or tau < 60:   # thin the directional-signal candidates (~every 15s, every tick in last minute)
                kmid, pmid = (ya + 1 - na) / 2, (ub + ua) / 2
                mk = model_p(ix, a, ts, close, mm["strike"], proxy_err.get(a, 0))
                mp = model_p(ix, a, ts, close, mm["ptb"], proxy_err.get(a, 0)) if mm["ptb"] else None
                # prices a reacting bot would actually get: next Kalshi snapshot >=3s later and the PM book at that moment
                nxt = None
                for kr2 in kr_all[ki + 1:ki + 4]:
                    if kr2[0] >= ts + 3:
                        j2 = bisect.bisect_right(pts, kr2[0]) - 1
                        if j2 >= 0 and kr2[0] - pts[j2] <= 6: nxt = (kr2[1], kr2[3], pr_all[j2][3], round(1 - pr_all[j2][1], 4))
                        break
                sig_rows.append((mm["ticker"], ts, tau, a, ya, na, ua, pdown, kmid, pmid, mk, mp, mm["y_k"], mm["y_pm"], nxt))
        # latency-robust re-check: re-price both legs at the NEXT recorded snapshot (>=3s later), as a bot that reacts would pay
        for seen, leg in ((seenA, "A"), (seenB, "B")):
            if not seen: continue
            nxt = [r for r in kr_all if r[0] >= seen["ts"] + 3][:1]
            if nxt:
                kr = nxt[0]; j = bisect.bisect_right(pts, kr[0]) - 1
                if j >= 0 and kr[0] - pts[j] <= 6:
                    _, ya, _, na, _ = kr; _, ub, _, ua, _ = pr_all[j]
                    c = (ya + kalshi_fee_pc(ya) + (1 - ub) + pm_fee_pc(1 - ub, a, kr[0])) if leg == "A" else (na + kalshi_fee_pc(na) + ua + pm_fee_pc(ua, a, kr[0]))
                    seen["delayed_cost"] = round(c, 4)
        if seenA: arb["A_kyes_pmdown"].append(seenA)
        if seenB: arb["B_kno_pmup"].append(seenB)
    arb_summary = {}
    for k, v in arb.items():
        arb_summary[k] = {"markets": len(v),
                          "apparent_edge_per_pair": round(statistics.fmean([1 - x["cost"] for x in v]), 4) if v else None,
                          "realized_pnl_per_pair": round(statistics.fmean([x["payout"] - x["cost"] for x in v]), 4) if v else None,
                          "both_legs_lost": sum(1 for x in v if x["payout"] == 0), "both_legs_won": sum(1 for x in v if x["payout"] == 2),
                          "delayed_fill_pnl_per_pair": round(statistics.fmean([x["payout"] - x["delayed_cost"] for x in v if "delayed_cost" in x]), 4) if v else None,
                          "still_arb_after_delay_pct": round(sum(1 for x in v if x.get("delayed_cost", 9) < 1) / max(1, sum(1 for x in v if "delayed_cost" in x)), 3) if v else None,
                          "median_top_qty": statistics.median([x["qty"] for x in v]) if v else None, "median_tau_s": statistics.median([x["tau"] for x in v]) if v else None}
    allarb = arb["A_kyes_pmdown"] + arb["B_kno_pmup"]
    arb_summary["all"] = {"markets": len(allarb), "apparent_edge_per_pair": round(statistics.fmean([1 - x["cost"] for x in allarb]), 4) if allarb else None,
                          "realized_pnl_per_pair": round(statistics.fmean([x["payout"] - x["cost"] for x in allarb]), 4) if allarb else None,
                          "delayed_fill_pnl_per_pair": round(statistics.fmean([x["payout"] - x["delayed_cost"] for x in allarb if "delayed_cost" in x]), 4) if allarb else None,
                          "still_arb_after_delay_pct": round(sum(1 for x in allarb if x.get("delayed_cost", 9) < 1) / max(1, sum(1 for x in allarb if "delayed_cost" in x)), 3) if allarb else None,
                          "both_legs_lost": sum(1 for x in allarb if x["payout"] == 0), "both_legs_won": sum(1 for x in allarb if x["payout"] == 2)}
    # ---------- 4. directional signals ----------
    def strat_entries(name, th, tau_lo, tau_hi, delayed=True):
        """first trigger per market; decide on the snapshot, fill at the next snapshot (delayed=True) -> (pnl_per_contract, cost, ts)"""
        out, done = [], set()
        for (tk, ts, tau, a, ya, na, ua, pdown, kmid, pmid, mk, mp, yk, ypm, nxt) in sig_rows:
            if tk in done or not (tau_lo <= tau <= tau_hi): continue
            if delayed and nxt is None: continue
            trade = None
            if name == "model_vs_kalshi" and mk is not None:
                if mk - ya - kalshi_fee_pc(ya) > th: trade = (ya + kalshi_fee_pc(ya), yk, "k_yes")
                elif (1 - mk) - na - kalshi_fee_pc(na) > th: trade = (na + kalshi_fee_pc(na), 1 - yk, "k_no")
            elif name == "model_vs_polymarket" and mp is not None:
                if mp - ua - pm_fee_pc(ua, a, ts) > th: trade = (ua + pm_fee_pc(ua, a, ts), ypm, "pm_up")
                elif (1 - mp) - pdown - pm_fee_pc(pdown, a, ts) > th: trade = (pdown + pm_fee_pc(pdown, a, ts), 1 - ypm, "pm_down")
            elif name == "pm_leads_kalshi":   # Polymarket mid as fair value, take Kalshi
                if pmid - ya - kalshi_fee_pc(ya) > th: trade = (ya + kalshi_fee_pc(ya), yk, "k_yes")
                elif (1 - pmid) - na - kalshi_fee_pc(na) > th: trade = (na + kalshi_fee_pc(na), 1 - yk, "k_no")
            elif name == "kalshi_leads_pm":
                if kmid - ua - pm_fee_pc(ua, a, ts) > th: trade = (ua + pm_fee_pc(ua, a, ts), ypm, "pm_up")
                elif (1 - kmid) - pdown - pm_fee_pc(pdown, a, ts) > th: trade = (pdown + pm_fee_pc(pdown, a, ts), 1 - ypm, "pm_down")
            elif name == "consensus_kalshi" and mk is not None and mp is not None:   # avg(model, PM) as fair, take Kalshi
                f = (mk + pmid) / 2
                if f - ya - kalshi_fee_pc(ya) > th: trade = (ya + kalshi_fee_pc(ya), yk, "k_yes")
                elif (1 - f) - na - kalshi_fee_pc(na) > th: trade = (na + kalshi_fee_pc(na), 1 - yk, "k_no")
            if trade and delayed:
                # re-price the chosen leg at the delayed snapshot (same side, same venue)
                ya2, na2, ua2, pdown2 = nxt
                leg = trade[2]
                px = {"k_yes": ya2, "k_no": na2, "pm_up": ua2, "pm_down": pdown2}[leg]
                fee = kalshi_fee_pc(px) if leg.startswith("k_") else pm_fee_pc(px, a, ts)
                trade = (px + fee, trade[1], leg)
            if trade:
                done.add(tk); out.append((trade[1] - trade[0], trade[0], ts))
        return out
    def stats(es):
        if not es: return {"n": 0}
        pnl = [e[0] for e in es]; cost = sum(e[1] for e in es)
        sd = statistics.pstdev(pnl) if len(pnl) > 1 else 0
        return {"n": len(es), "win_rate": round(sum(1 for p in pnl if p > 0) / len(pnl), 3), "pnl_per_contract": round(statistics.fmean(pnl), 4),
                "roi_on_cost": round(sum(pnl) / cost, 4), "t_stat": round(statistics.fmean(pnl) / (sd / math.sqrt(len(pnl))), 2) if sd > 0 else None}
    strategies = {}
    windows = {"early(600-180s)": (180, 600), "late(60-5s)": (5, 60)}
    for name in ["model_vs_kalshi", "model_vs_polymarket", "pm_leads_kalshi", "kalshi_leads_pm", "consensus_kalshi"]:
        for wname, (lo, hi) in windows.items():
            grid = {}
            for th in [0.02, 0.04, 0.06, 0.08, 0.10]:
                es = strat_entries(name, th, lo, hi, delayed=True)
                es0 = strat_entries(name, th, lo, hi, delayed=False)
                grid[th] = {"train": stats([e for e in es if e[2] < SPLIT_TS]), "test": stats([e for e in es if e[2] >= SPLIT_TS]),
                            "test_instant_fill": stats([e for e in es0 if e[2] >= SPLIT_TS])}
            # pick threshold on TRAIN only (best roi with n>=30), report its TEST
            cands = [(v["train"].get("roi_on_cost", -9), th) for th, v in grid.items() if v["train"].get("n", 0) >= 30]
            best = max(cands)[1] if cands else None
            strategies[f"{name} | {wname}"] = {"chosen_threshold": best, "train": grid[best]["train"] if best else None,
                                               "test": grid[best]["test"] if best else None,
                                               "test_instant_fill": grid[best]["test_instant_fill"] if best else None, "grid": {str(k): v for k, v in grid.items()}}
    out = {"generated_et": time.strftime("%Y-%m-%d %H:%M:%S ET"), "runtime_s": round(time.time() - t0, 1),
           "data": {"kalshi_markets_settled": len(st), "kalshi_markets_with_books": sum(1 for m in matched),
                    "pm_windows_recorded": len(P), "matched_windows_both_resolved": len(res_pairs),
                    "kalshi_book_rows": sum(len(v) for v in K.values()), "pm_book_rows": sum(len(v) for v in P.values()),
                    "first_close_et": time.strftime("%Y-%m-%d %H:%M", time.localtime(min(m["close"] for m in matched))),
                    "last_close_et": time.strftime("%Y-%m-%d %H:%M", time.localtime(max(m["close"] for m in matched))),
                    "train_split": "train = closes before 2026-12-01 ET (Nov 20-28 recordings), test = Dec 2-4"},
           "calibration": calibration, "head_to_head": h2h, "resolution_basis": basis, "cross_venue_arb": arb_summary,
           "arb_examples": sorted(allarb, key=lambda x: x["cost"])[:10], "strategies": strategies, "proxy_err_usd": {a: round(v, 4) for a, v in proxy_err.items()}}
    os.makedirs(DATA, exist_ok=True)
    json.dump(out, open(os.path.join(DATA, "backtest.json"), "w"), indent=1, default=str)
    return out
if __name__ == "__main__":
    o = run(); print(json.dumps({k: o[k] for k in ["data", "head_to_head", "resolution_basis", "cross_venue_arb"]}, indent=1))
