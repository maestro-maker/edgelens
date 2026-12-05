"""Tiny read-only HTTP helper (GET only, by design)."""
import json, time, urllib.request, urllib.error
UA = {"User-Agent": "edgelens/0.1 (read-only research)", "Accept": "application/json"}
def get_json(url, timeout=10, retries=2, backoff=1.5):
    last = None
    for i in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504): raise
        except Exception as e:
            last = e
        time.sleep(backoff * (i + 1))
    raise last
