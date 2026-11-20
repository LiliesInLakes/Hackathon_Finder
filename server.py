"""python server.py  -> http://localhost:8000  (serves index.html; the page's Refresh button calls /api/refresh to re-scrape)"""
import json, threading, webbrowser, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import scraper

class H(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
    def _json(self, o, code=200):
        b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/api/status"): return self._json(scraper.STATUS)
        super().do_GET()
    def do_POST(self):
        if self.path.startswith("/api/refresh"):
            n = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(n) or b"{}")
            if scraper.STATUS["running"]: return self._json({"started": False, "reason": "already running"})
            threading.Thread(target=scraper.run, args=(bool(body.get("fast")),), daemon=True).start()
            return self._json({"started": True})
        self._json({"error": "not found"}, 404)
    def log_message(self, *a): pass

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.exists("data.js"): open("data.js", "w").write("window.HACKATHONS=[];")
    print("Open http://localhost:8000  (Ctrl+C to stop)")
    threading.Timer(1, lambda: webbrowser.open("http://localhost:8000")).start()
    ThreadingHTTPServer(("", 8000), H).serve_forever()
