"""GY-271 Viewer: reads http://<ESP IP>/data on the local network and shows the magnetometer live.

Only the standard library (tkinter + urllib), so nothing to install.
"""
import json
import math
import threading
import time
import tkinter as tk
import urllib.request
from collections import deque
from pathlib import Path
from tkinter import ttk

SETTINGS = Path(__file__).with_name("settings.json")
POLL_S = 0.5
HISTORY = 240  # points on the graph (~2 min at 0.5 s)


def load_settings():
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(d):
    try:
        SETTINGS.write_text(json.dumps(d, indent=2), encoding="utf-8")
    except OSError:
        pass


def fetch(ip):
    url = ip if ip.startswith("http") else f"http://{ip}"
    with urllib.request.urlopen(url.rstrip("/") + "/data", timeout=2) as r:
        return json.loads(r.read().decode("utf-8"))


def magnitude(d):
    return math.sqrt(d["x"] ** 2 + d["y"] ** 2 + d["z"] ** 2)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GY-271 Viewer")
        self.geometry("760x560")
        self.minsize(620, 480)
        s = load_settings()
        self.ip = tk.StringVar(value=s.get("ip", "gy271.local"))
        self.threshold = tk.StringVar(value=str(s.get("threshold", 150)))
        self.baseline = s.get("baseline")  # [x, y, z] of the empty spot
        self.hist = deque(maxlen=HISTORY)
        self.latest = None
        self.error = None
        self.running = False
        self.gen = 0

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="IP на ESP:").pack(side="left")
        ttk.Entry(top, textvariable=self.ip, width=18).pack(side="left", padx=6)
        self.btn = ttk.Button(top, text="Поврзи", command=self.toggle)
        self.btn.pack(side="left")
        self.status = ttk.Label(top, text="Не е поврзано", foreground="gray")
        self.status.pack(side="left", padx=12)

        vals = ttk.Frame(self, padding=(10, 0))
        vals.pack(fill="x")
        self.labels = {}
        for i, (key, name) in enumerate([("x", "X"), ("y", "Y"), ("z", "Z"), ("mag", "|B|"),
                                         ("heading", "Насока °"), ("delta", "Δ од празно"),
                                         ("battery_volts", "Батерија V"), ("battery_pct", "Батерија %")]):
            f = ttk.Frame(vals, padding=4)
            f.grid(row=i // 4, column=i % 4, sticky="w")
            ttk.Label(f, text=name, foreground="gray").pack(anchor="w")
            lbl = ttk.Label(f, text="–", font=("Segoe UI", 20, "bold"), width=8)
            lbl.pack(anchor="w")
            self.labels[key] = lbl

        cal = ttk.Frame(self, padding=10)
        cal.pack(fill="x")
        ttk.Button(cal, text="Калибрирај (празно место)", command=self.calibrate).pack(side="left")
        ttk.Label(cal, text="Праг Δ:").pack(side="left", padx=(16, 4))
        ttk.Entry(cal, textvariable=self.threshold, width=7).pack(side="left")
        self.car = tk.Label(cal, text="—", font=("Segoe UI", 16, "bold"), width=12, bg="#ddd")
        self.car.pack(side="right")

        self.canvas = tk.Canvas(self, bg="#11151c", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(200, self.refresh)

    # --- network (background thread, so the window never freezes) ---
    def toggle(self):
        if self.running:
            self.running = False
            self.btn.config(text="Поврзи")
            return
        self.running = True
        self.btn.config(text="Прекини")
        self.persist()
        # tkinter variables may only be read on the main thread, so pass the IP in
        self.gen += 1  # an older thread still sleeping sees a new gen and exits
        self.latest, self.error = None, None
        self.hist.clear()
        threading.Thread(target=self.poll, args=(self.ip.get().strip(), self.gen), daemon=True).start()

    def poll(self, ip, gen):
        while self.running and gen == self.gen:
            try:
                d = fetch(ip)
                d["mag"] = magnitude(d)
                if gen == self.gen:  # drop a reply that arrives after a reconnect
                    self.latest, self.error = d, None
                    self.hist.append(d)
            except Exception as e:  # timeouts, bad JSON, ESP offline: show it, keep trying
                if gen == self.gen:
                    self.error = str(e)
            time.sleep(POLL_S)

    # --- UI ---
    def delta(self, d):
        if not self.baseline:
            return None
        bx, by, bz = self.baseline
        return math.sqrt((d["x"] - bx) ** 2 + (d["y"] - by) ** 2 + (d["z"] - bz) ** 2)

    def calibrate(self):
        recent = list(self.hist)[-10:]
        if not recent:
            self.status.config(text="Прво поврзи се со ESP", foreground="orange")
            return
        self.baseline = [sum(d[k] for d in recent) / len(recent) for k in ("x", "y", "z")]
        self.persist()
        self.status.config(text=f"Калибрирано од {len(recent)} мерења", foreground="green")

    def refresh(self):
        d = self.latest
        if self.running and self.error:
            self.status.config(text="Нема врска: " + self.error[:60], foreground="red")
        elif self.running and d:
            self.status.config(text="Поврзано", foreground="green")
        if d:
            for k, lbl in self.labels.items():
                v = self.delta(d) if k == "delta" else d.get(k)
                lbl.config(text="–" if v is None else (f"{v:.0f}" if k != "battery_volts" else f"{v:.2f}"))
            dl = self.delta(d)
            try:
                thr = float(self.threshold.get())
            except ValueError:
                thr = None
            if dl is None or thr is None:
                self.car.config(text="Калибрирај", bg="#ddd")
            elif dl > thr:
                self.car.config(text="🚗 КОЛА", bg="#ffb400")
            else:
                self.car.config(text="ПРАЗНО", bg="#2fd08a")
            if d["x"] == d["y"] == d["z"] == 0:
                self.status.config(text="X/Y/Z се 0: можеби модулот е QMC5883L (0x0D), не HMC", foreground="orange")
        self.draw()
        self.after(250, self.refresh)

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        pts = list(self.hist)
        if len(pts) < 2 or w < 50:
            c.create_text(w / 2, h / 2, text="Графикот се појавува кога ќе стигнат податоци", fill="#9aa4b2")
            return
        series = [("x", "#ff6b6b"), ("y", "#4dabf7"), ("z", "#51cf66"), ("mag", "#ffffff")]
        lo = min(min(p[k] for p in pts) for k, _ in series)
        hi = max(max(p[k] for p in pts) for k, _ in series)
        if hi - lo < 1:
            hi, lo = hi + 1, lo - 1
        pad = 24
        sx = (w - 2 * pad) / (HISTORY - 1)
        sy = (h - 2 * pad) / (hi - lo)
        off = HISTORY - len(pts)
        for k, col in series:
            xy = []
            for i, p in enumerate(pts):
                xy += [pad + (i + off) * sx, h - pad - (p[k] - lo) * sy]
            c.create_line(*xy, fill=col, width=2 if k == "mag" else 1)
        for i, (k, col) in enumerate(series):
            c.create_text(pad + i * 60, 12, text=k.upper() if k != "mag" else "|B|", fill=col, anchor="w")
        c.create_text(w - pad, 12, text=f"{hi:.0f}", fill="#9aa4b2", anchor="e")
        c.create_text(w - pad, h - 10, text=f"{lo:.0f}", fill="#9aa4b2", anchor="e")

    def persist(self):
        try:
            thr = float(self.threshold.get())
        except ValueError:
            thr = 150
        save_settings({"ip": self.ip.get().strip(), "threshold": thr, "baseline": self.baseline})

    def on_close(self):
        self.running = False
        self.persist()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
