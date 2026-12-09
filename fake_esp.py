"""Fake ESP for testing the viewer without hardware: python fake_esp.py, then connect to 127.0.0.1:8090.

Every 10 s a "car" parks over the sensor for 5 s.
"""
import json
import random
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


PAGE_H = Path(__file__).with_name("firmware") / "include" / "page.h"


def raw(tag):
    # the same text the real ESP serves, cut from the R"TAG(...)TAG" literal in page.h
    t = PAGE_H.read_text(encoding="utf-8")
    return t.split(f'R"{tag}(', 1)[1].split(f'){tag}"', 1)[0].encode()


def icon(n):
    import sys
    sys.path.insert(0, str(PAGE_H.parent.parent / "tools"))
    from make_icons import png
    return png(n)


STATIC = {"/": ("text/html; charset=utf-8", lambda: raw("HTML")),
          "/manifest.json": ("application/manifest+json", lambda: raw("JSON")),
          "/sw.js": ("text/javascript", lambda: raw("JS")),
          "/icon-192.png": ("image/png", lambda: icon(192)),
          "/icon-512.png": ("image/png", lambda: icon(512))}


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in STATIC:
            ctype, make = STATIC[self.path]
            body = make()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))  # the real ESP sends it too
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path != "/data":
            self.send_error(404)
            return
        car = int(time.time()) % 10 < 5
        n = lambda: random.uniform(-4, 4)
        d = {"x": 120 + n() + (260 if car else 0), "y": -80 + n(), "z": 400 + n() - (180 if car else 0),
             "heading": 326.3, "battery_pct": 87, "battery_mah": 391, "battery_volts": 4.08}
        body = json.dumps(d).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")  # like the real firmware
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # stands in for the home server's /api/ingest/<spot> when testing the forward option
        n = int(self.headers.get("Content-Length", 0))
        d = json.loads(self.rfile.read(n) or b"{}")
        ok = self.path.startswith("/api/ingest/") and all(k in d for k in ("x", "y", "z"))
        print("INGEST", self.path, "ok" if ok else "bad", flush=True)
        body = json.dumps({"status": "occupied" if d.get("x", 0) > 250 else "vacant"} if ok else {"error": "bad"}).encode()
        self.send_response(200 if ok else 400)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8090), H).serve_forever()
