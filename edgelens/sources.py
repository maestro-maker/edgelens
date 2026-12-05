"""Live, public, READ-ONLY market data. Every function is an HTTP GET to a public endpoint; there is no auth, no wallet,
no order, no signing code anywhere in this project.
  - Jupiter Predict (Solana): api.jup.ag/prediction/v1  - Polymarket 15m up/down markets as traded from a Solana wallet
  - Jupiter Forecast / BisonFi (Solana-native outcome tokens): listing via the same API (no public price endpoint yet)
  - Jupiter Perps (Solana): perps-api.jup.ag            - mark price, 24h stats, borrow rates/utilization
  - Kalshi: api.elections.kalshi.com/trade-api/v2       - KX{BTC,ETH,SOL,XRP}15M markets + order books
  - Polymarket CLOB: gamma-api / clob.polymarket.com    - the underlying book Jupiter Predict routes to
  - Coinbase Exchange: spot + 1m candles (volatility for the fair-value model)"""
import json, math, threading, time
from .http import get_json
ASSETS = ["BTC", "ETH", "SOL", "XRP"]
JUP_PREDICT = "https://api.jup.ag/prediction/v1"
JUP_PERPS = "https://perps-api.jup.ag/v1"
KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
PERP_MINTS = {"SOL": "So11111111111111111111111111111111111111112", "ETH": "7vfCXTUXx5WJV5JADk17DUJ4ksgau7utNKj4b963voxs",
              "BTC": "3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh"}
_jup_lock = threading.Lock(); _jup_last = [0.0]
def jup_get(path):
    """Keyless Jupiter access is ~0.5 req/s: serialize and space calls."""
    with _jup_lock:
        wait = 2.1 - (time.time() - _jup_last[0])
        if wait > 0: time.sleep(wait)
        try: return get_json(JUP_PREDICT + path, timeout=15)
        finally: _jup_last[0] = time.time()

def jupiter_predict_15m():
    """{asset: {event_id, slug, window_start, up_bid, up_ask, volume}} for live Polymarket 15m up/down events on Jupiter Predict."""
    d = jup_get("/events?category=crypto&tags=15m&includeMarkets=true&filter=live&end=30")
    out = {}
    for e in d.get("data", []):
        slug = (e.get("metadata") or {}).get("slug") or ""
        a = slug.split("-")[0].upper()
        if a not in ASSETS or "-updown-15m-" not in slug: continue
        up = next((m for m in e.get("markets", []) if m.get("title") == "Up"), None)
        if not up or not up.get("pricing"): continue
        pr = up["pricing"]
        start = int(slug.rsplit("-", 1)[1])
        if a in out and out[a]["window_start"] > start: continue
        out[a] = {"event_id": e["eventId"], "slug": slug, "window_start": start, "close_ts": start + 900,
                  "up_ask": pr["buyYesPriceUsd"] / 1e6 or None, "up_bid": pr["sellYesPriceUsd"] / 1e6 or None,
                  "volume_usd": pr.get("volume"), "market_id": up["marketId"]}
    return out

def jupiter_forecast_listing():
    """Solana-native BisonFi up/down markets currently tradable (prices are on-chain only; listed for coverage)."""
    d = jup_get("/events?provider=bisonfi&includeMarkets=true&end=60")
    now = time.time(); out = []
    for e in d.get("data", []):
        for m in e.get("markets", []):
            if m.get("tradable") and m.get("openTime", 0) <= now < m.get("closeTime", 0):
                out.append({"title": e["metadata"]["title"], "side": m.get("title"), "close_ts": m["closeTime"],
                            "market_pda": m.get("marketPda"), "outcome_mint": m.get("outcomeMint")})
    return out

def jupiter_perps():
    out = {}
    for a, mint in PERP_MINTS.items():
        try:
            st = get_json(f"{JUP_PERPS}/market-stats?mint={mint}", timeout=8)
            pi = get_json(f"{JUP_PERPS}/pool-info?mint={mint}", timeout=8)
            out[a] = {"mark": float(st["price"]), "chg24h_pct": float(st["priceChange24H"]), "vol24h_usd": float(st["volume"]),
                      "long_borrow_pct_hr": float(pi["longBorrowRatePercent"]), "short_borrow_pct_hr": float(pi["shortBorrowRatePercent"]),
                      "long_util_pct": float(pi["longUtilizationPercent"]), "short_util_pct": float(pi["shortUtilizationPercent"])}
        except Exception as ex:
            out[a] = {"error": str(ex)[:80]}
    return out

def kalshi_15m():
    out = {}
    for a in ASSETS:
        try:
            ms = get_json(f"{KALSHI}/markets?series_ticker=KX{a}15M&status=open&limit=10", timeout=8).get("markets", [])
            now_iso = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() + 2))
            ms = [x for x in ms if x["close_time"][:19] > now_iso]   # skip a window that just closed but is still listed 'open'
            if not ms: continue
            m = min(ms, key=lambda x: x["close_time"])
            ob = get_json(f"{KALSHI}/markets/{m['ticker']}/orderbook?depth=5", timeout=8).get("orderbook_fp") or {}
            yb = [(float(p), float(s)) for p, s in (ob.get("yes_dollars") or [])]
            nb = [(float(p), float(s)) for p, s in (ob.get("no_dollars") or [])]
            yes_bid = max((p for p, _ in yb), default=None); no_bid = max((p for p, _ in nb), default=None)
            close = time.mktime(time.strptime(m["close_time"][:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
            out[a] = {"ticker": m["ticker"], "strike": m.get("floor_strike"), "close_ts": close,
                      "yes_ask": round(1 - no_bid, 4) if no_bid is not None else None, "no_ask": round(1 - yes_bid, 4) if yes_bid is not None else None,
                      "yes_bid": yes_bid, "no_bid": no_bid}
        except Exception as ex:
            out[a] = {"error": str(ex)[:80]}
    return out

def polymarket_clob(slug):
    ev = get_json(f"https://gamma-api.polymarket.com/events?slug={slug}", timeout=8)
    m = ev[0]["markets"][0]; ids = json.loads(m["clobTokenIds"]); outs = json.loads(m.get("outcomes") or '["Up","Down"]')
    meta = ev[0].get("eventMetadata") or {}
    b = get_json(f"https://clob.polymarket.com/book?token_id={dict(zip(outs, ids))['Up']}", timeout=8)
    bids = sorted((float(x["price"]) for x in b.get("bids", [])), reverse=True); asks = sorted(float(x["price"]) for x in b.get("asks", []))
    return {"up_bid": bids[0] if bids else None, "up_ask": asks[0] if asks else None, "price_to_beat": meta.get("priceToBeat")}

def coinbase_spot_and_sigma(a):
    """spot mid + per-second log vol from the last ~30 one-minute candles"""
    t = get_json(f"https://api.exchange.coinbase.com/products/{a}-USD/ticker", timeout=6)
    S = (float(t["bid"]) + float(t["ask"])) / 2
    c = get_json(f"https://api.exchange.coinbase.com/products/{a}-USD/candles?granularity=60", timeout=6)[:31]
    closes = [x[4] for x in reversed(c)]
    r = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    sig = math.sqrt(sum(x * x for x in r) / max(1, len(r)) / 60.0) if r else None
    return S, max(sig or 0, 2e-5)
