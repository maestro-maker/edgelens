"""Fetch official Polymarket resolutions (and Chainlink priceToBeat/finalPrice) for every recorded 15m slug.
Public Gamma API, GET only. Cached in data/pm_results.json."""
import gzip, glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from . import BOOKS, DATA
from .http import get_json
PATH = os.path.join(DATA, "pm_results.json")
def recorded_slugs():
    s = set()
    for f in sorted(glob.glob(os.path.join(BOOKS, "pm_*.jsonl.gz"))):
        for l in gzip.open(f):
            s.add(json.loads(l)["slug"])
    return s
def fetch_one(slug):
    try:
        d = get_json(f"https://gamma-api.polymarket.com/events?slug={slug}")
        m = d[0]["markets"][0]; meta = d[0].get("eventMetadata") or {}
        op = json.loads(m.get("outcomePrices") or "[]")
        res, src = None, None
        if m.get("closed") and op and max(map(float, op)) > 0.99:
            res, src = ("up" if float(op[0]) > 0.5 else "down"), "outcomePrices"
        elif meta.get("finalPrice") is not None and meta.get("priceToBeat") is not None:
            # Up iff Chainlink TWAP final >= priceToBeat (market rule); used when Gamma hasn't flipped outcomePrices yet
            res, src = ("up" if meta["finalPrice"] >= meta["priceToBeat"] else "down"), "chainlink_meta"
        return slug, {"result": res, "result_src": src, "price_to_beat": meta.get("priceToBeat"), "final_price": meta.get("finalPrice"),
                      "volume": m.get("volumeNum"), "taker_base_fee": m.get("takerBaseFee")}
    except Exception as e:
        return slug, {"error": str(e)[:120]}
def main():
    cache = json.load(open(PATH)) if os.path.exists(PATH) else {}
    todo = [s for s in recorded_slugs() if not cache.get(s, {}).get("result_src")]
    print(f"fetching {len(todo)} slugs ({len(cache)} cached)", file=sys.stderr)
    with ThreadPoolExecutor(4) as ex:
        for i, (slug, r) in enumerate(ex.map(fetch_one, todo)):
            cache[slug] = r
            if i % 200 == 0: print(i, slug, r.get("result"), file=sys.stderr)
    os.makedirs(DATA, exist_ok=True)
    json.dump(cache, open(PATH, "w"), indent=0)
    print("resolved:", sum(1 for v in cache.values() if v.get("result")), "of", len(cache), file=sys.stderr)
if __name__ == "__main__": main()
