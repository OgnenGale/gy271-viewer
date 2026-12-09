"""GY-271 home server.

- Polls the ESP on the home Wi-Fi when it is there.
- Accepts readings relayed by the phone (POST /api/push) when the ESP is on the phone's hotspot.
- Serves the installable app (/), which reads GET /api/latest.

It listens on 127.0.0.1 only; phones reach it through `tailscale serve` (HTTPS, tailnet only),
so nothing is open to the LAN or the internet and no token is needed.

    python server.py            (settings in config.json next to this file)
"""
import json
import math
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config.json"
DEFAULTS = {"port": 8100, "esp_home_url": "http://192.168.0.106", "poll_s": 1.0}
sys.path.insert(0, str(HERE.parent / "firmware" / "tools"))
from make_icons import png  # noqa: E402  (same icon as the ESP page)

ICONS = {"/icon-192.png": png(192), "/icon-512.png": png(512)}
WEB = HERE / "web"
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/manifest.json": ("manifest.json", "application/manifest+json"),
          "/sw.js": ("sw.js", "text/javascript")}
MAX_BODY = 4096
KEYS = ("x", "y", "z", "heading", "battery_pct", "battery_mah", "battery_volts")


def load_config():
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG.read_text(encoding="utf-8")))
    except FileNotFoundError:
        CONFIG.write_text(json.dumps(DEFAULTS, indent=2), encoding="utf-8")
    return cfg


def validate(d):
    """Keep only known numeric fields; x, y, z are required. Raises ValueError."""
    if not isinstance(d, dict):
        raise ValueError("JSON object expected")
    out = {}
    for k in KEYS:
        v = d.get(k)
        if v is None and k in ("x", "y", "z"):
            raise ValueError(f"missing {k}")
        if v is not None:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError(f"{k} must be a number")
            out[k] = v
    return out


class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.reading, self.source, self.t = None, None, 0.0

    def set(self, reading, source):
        with self.lock:
            self.reading, self.source, self.t = reading, source, time.time()

    def latest(self):
        with self.lock:
            age = None if not self.t else round(time.time() - self.t, 1)
            return {"reading": self.reading, "source": self.source, "age_s": age}


def poll_home(state, cfg, stop):
    url = cfg["esp_home_url"].rstrip("/") + "/data"
    while not stop.is_set():
        try:
            with urllib.request.urlopen(url, timeout=1.5) as r:
                state.set(validate(json.loads(r.read())), "home")
        except Exception:
            pass  # ESP not on the home Wi-Fi right now: the phone relay may be feeding us instead
        stop.wait(cfg["poll_s"])


def make_handler(state):
    class H(BaseHTTPRequestHandler):
        def send(self, code, body, ctype="application/json"):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/latest":
                return self.send(200, state.latest())
            if path in ICONS:
                return self.send(200, ICONS[path], "image/png")
            if path in STATIC:
                name, ctype = STATIC[path]
                return self.send(200, (WEB / name).read_bytes(), ctype)
            self.send(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/api/push":
                return self.send(404, {"error": "not found"})
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BODY:
                return self.send(400, {"error": "bad length"})
            try:
                reading = validate(json.loads(self.rfile.read(n)))
            except (ValueError, json.JSONDecodeError) as e:
                return self.send(400, {"error": str(e)})
            state.set(reading, "phone")
            self.send(200, {"ok": True})

        def log_message(self, *a):
            pass

    return H


def serve(cfg, state=None):
    state = state or State()
    httpd = ThreadingHTTPServer(("127.0.0.1", cfg["port"]), make_handler(state))
    stop = threading.Event()
    threading.Thread(target=poll_home, args=(state, cfg, stop), daemon=True).start()
    return httpd, stop


if __name__ == "__main__":
    cfg = load_config()
    httpd, _ = serve(cfg)
    print(f"GY-271 server on http://127.0.0.1:{cfg['port']}  (home ESP: {cfg['esp_home_url']})", flush=True)
    httpd.serve_forever()
