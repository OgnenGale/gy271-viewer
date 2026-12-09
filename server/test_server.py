"""Self-check for server.py: python fake_esp.py in another window, then python server/test_server.py."""
import json
import threading
import time
import urllib.error
import urllib.request

import server

PORT = 8199


def get(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=3) as r:
        return r.status, r.read()


def post(path, data):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=data, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# validation
assert server.validate({"x": 1, "y": 2, "z": 3, "evil": "<script>"}) == {"x": 1, "y": 2, "z": 3}
for bad in ({"x": 1, "y": 2}, {"x": "1", "y": 2, "z": 3}, {"x": True, "y": 2, "z": 3}, [1, 2, 3]):
    try:
        server.validate(bad)
        raise AssertionError(f"accepted {bad}")
    except ValueError:
        pass

# 1) ESP on the home Wi-Fi: the server polls it on its own
httpd, stop = server.serve({"port": PORT, "esp_home_url": "http://127.0.0.1:8090", "poll_s": 0.3})
threading.Thread(target=httpd.serve_forever, daemon=True).start()
time.sleep(1.2)
latest = json.loads(get("/api/latest")[1])
assert latest["source"] == "home" and latest["reading"]["x"] and latest["age_s"] < 2, latest

# 2) ESP away from home: the phone relays readings
stop.set()
time.sleep(0.5)
assert post("/api/push", b'{"x": 5, "y": 6, "z": 7, "battery_pct": 50}') == (200, {"ok": True})
latest = json.loads(get("/api/latest")[1])
assert latest["source"] == "phone" and latest["reading"] == {"x": 5, "y": 6, "z": 7, "battery_pct": 50}, latest
assert post("/api/push", b'{"x": 1}')[0] == 400
assert post("/api/push", b"not json")[0] == 400
assert post("/api/push", b"{" + b" " * 5000 + b"}")[0] == 400

# 3) the installable app's files
for path, start in (("/", b"<!DOCTYPE html>"), ("/manifest.json", b"{"), ("/sw.js", b"//"), ("/icon-192.png", b"\x89PNG")):
    code, body = get(path)
    assert code == 200 and body.startswith(start), path
manifest = json.loads(get("/manifest.json")[1])
assert manifest["display"] == "standalone" and len(manifest["icons"]) == 2

httpd.shutdown()
print("OK")
