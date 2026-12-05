"""Local read-only web UI: python3 -m edgelens serve  ->  http://127.0.0.1:8787"""
import json, os, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from . import ROOT, DATA
from .scan import snapshot
_cache = {"t": 0, "snap": None}; _lock = threading.Lock()
def cached_scan(max_age=12):
    with _lock:
        if not _cache["snap"] or time.time() - _cache["t"] > max_age:
            _cache["snap"] = snapshot(); _cache["t"] = time.time()
        return _cache["snap"]
class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.path.split("?")[0]
        try:
            if p in ("/", "/index.html"): return self._send(200, open(os.path.join(ROOT, "web", "index.html"), "rb").read(), "text/html; charset=utf-8")
            if p == "/api/backtest": return self._send(200, open(os.path.join(DATA, "backtest.json"), "rb").read(), "application/json")
            if p == "/api/scan": return self._send(200, json.dumps(cached_scan(), default=str), "application/json")
            return self._send(404, "not found", "text/plain")
        except Exception as e:
            return self._send(500, json.dumps({"error": str(e)}), "application/json")
    def log_message(self, *a): pass
def serve(port=8787, host="127.0.0.1"):
    print(f"EdgeLens UI on http://{host}:{port}  (read-only; Ctrl-C to stop)")
    ThreadingHTTPServer((host, port), H).serve_forever()
