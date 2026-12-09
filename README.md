# GY-271 Viewer

Live view of a GY-271 (HMC5883L) magnetometer on an ESP32, used to test whether it can detect a car parked above it. Part of a smart parking university project.

```
ESP32 + GY-271 ──Wi-Fi──► home PC server ──Tailscale (HTTPS)──► phone / PC app
       │                         ▲
       └── phone hotspot ──► app on the phone relays readings ──┘
```

- **At home** the PC server reads the ESP over the home Wi-Fi.
- **Away**, the ESP joins the phone's hotspot. The app on the phone reads it directly and forwards the readings to the PC over Tailscale.
- Anyone on the tailnet sees the same data in the app. Nothing is exposed to the internet.

## Parts

| Folder / file | What it is |
|---|---|
| `firmware/` | PlatformIO project for the ESP32 (`esp32dev`). Serves `GET /data` (JSON: x, y, z, heading, battery) and a phone page at `/`. GY-271 on I2C SDA 21 / SCL 22, battery divider on GPIO35. |
| `server/` | Home server (Python standard library only). Polls the ESP, accepts relayed readings at `POST /api/push`, and serves the installable app. Listens on 127.0.0.1 only. |
| `app.py` | Desktop viewer (Tkinter) that reads the ESP directly on the same network. |
| `android_app/` | Expo WebView shell for building an APK (optional, needs an Expo account). |
| `fake_esp.py` | Fake ESP for testing without hardware. |

## Setup

1. **Firmware:** copy `firmware/include/secrets.example.h` to `secrets.h` and fill in the Wi-Fi networks. Then build and upload with PlatformIO.
2. **Server:** run `server/Start GY271 Server.bat`. The first run writes `server/config.json`; set `esp_home_url` there to the ESP's address on the home Wi-Fi.
3. **Tailscale HTTPS:** run `tailscale serve --bg --https=8443 http://localhost:8100`.
4. **Phone:** with Tailscale on, open `https://<pc>.<tailnet>.ts.net:8443` in Chrome and choose **Install**. The first time the ESP is on the hotspot, allow Chrome's local network access prompt.

## Tests

With `python fake_esp.py` running:

```powershell
python test_app.py
python server/test_server.py
```

## Wiring

| GY-271 | ESP32 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SCL | GPIO22 |
| SDA | GPIO21 |

Battery: TP4056 `OUT+` → `VIN`, `OUT-` → `GND`. Never connect the battery to 3V3, and unplug it before connecting USB.
