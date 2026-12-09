"""Self-check: python fake_esp.py in one window, then python test_app.py."""
import time

import app

a = app.App()
a.withdraw()
a.ip.set("127.0.0.1:8090")
a.toggle()
for _ in range(16):
    a.update()
    time.sleep(0.25)
a.calibrate()
assert a.baseline and len(a.hist) > 2 and a.error is None
assert a.delta({"x": a.baseline[0] + 260, "y": a.baseline[1], "z": a.baseline[2] - 180}) > 150
a.toggle()
a.ip.set("127.0.0.1:1")  # reconnect to a dead address: the old thread must stop
a.toggle()
for _ in range(14):
    a.update()
    time.sleep(0.25)
assert a.error and not a.hist
a.running = False
a.destroy()
print("OK")
