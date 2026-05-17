# CLAUDE.md — Stabilo Platform

## What this repo is

Medical VR rehabilitation system. Patient stands on a motorised balance platform wearing a VR headset. Two USB cameras track body posture. A clinician controls the session from a mobile app over Tailscale. Platform motion is synchronised to the VR game by an ESP32-S3 MCU.

Single monorepo — shared protocol, small team, no independent release cadence per component.

## How to run (mock mode, no hardware)

```bash
# First time — install all dependencies
cd services/mcu-bridge   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ../..
cd services/pose-tracker && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ../..
cd libs/stabilo-bus-py   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && .venv/bin/pip install websockets && cd ../..
cd services/mocks        && python3 -m venv .venv && .venv/bin/pip install pyzmq msgpack && .venv/bin/pip install -e ../../libs/stabilo-bus-py && cd ../..
cd apps/main-desktop     && flutter pub get && cd ../..

# Launch
cd apps/main-desktop && flutter run -d macos
# In the app: Setup → Backend Services → Start All
```

## How to test

```bash
cd services/pose-tracker && .venv/bin/pytest -q   # 31 tests
cd services/mcu-bridge   && .venv/bin/pytest -q   # 48 tests
cd apps/main-desktop     && flutter test           # 37 tests
libs/stabilo-bus-py/.venv/bin/python services/smoke_test.py  # integration
```

## Architecture

```
[2× USB cameras] ──► pose-tracker ─┐
                                    ├──► ZMQ proxy :5550/5551 ──► zmq_ws_bridge :8765 ──► Flutter apps
[ESP32-S3 MCU] ── USB ──► mcu-bridge ─┘                                                └──► Unity VR
```

ZMQ XPUB/XSUB proxy at :5550/5551 (telemetry) and :5560/5561 (commands). Wire format: MessagePack. WebSocket bridge re-publishes as JSON for Flutter.

## Key components

| Component | Tech | Notes |
|---|---|---|
| `apps/main-desktop` | Flutter macOS | Session orchestrator + Setup GUI (service launcher + calibration wizard) |
| `apps/display-monitor` | Flutter macOS | Live CoG dot + COCO-17 skeleton wireframe |
| `apps/doctor-mobile` | Flutter macOS/iOS | CoG dial + session controls; connects over Tailscale on real device |
| `services/pose-tracker` | Python, OpenCV | Stereo 3D pose via ChArUco/YOLO; publishes `pose` + `orientation` |
| `services/mcu-bridge` | Python, pyserial | ESP32-S3 COBS serial ↔ ZMQ; publishes `cog`; mock mode with `--port mock` |
| `services/zmq_ws_bridge.py` | Python asyncio | ZMQ → WebSocket bridge on port 8765 |
| `firmware/platform-mcu` | ESP32-S3 / ESP-IDF | Load cells + motor driver |
| `libs/stabilo-bus-*` | Py / Dart / C# | Shared ZMQ bus client libraries |

## macOS entitlements

`apps/main-desktop` has sandbox **removed** — required for `Process.start` to launch Python subprocesses. Network client entitlement is kept. Do not re-add sandbox.

## Python venvs

Each Python package has its own `.venv` under its directory. No global virtualenv. Use full paths:
- macOS/Linux: `.venv/bin/<name>`
- Windows: `.venv\Scripts\<name>.exe`

`PYTHONUNBUFFERED=1` is injected automatically by the Flutter subprocess runner. The Flutter app's `RepoPaths` class auto-detects the correct venv path per platform.

## ZMQ topics

| Topic | Publisher | Subscribers | Rate |
|---|---|---|---|
| `cog` | mcu-bridge | display-monitor, doctor-mobile, Unity | ~60 Hz |
| `pose` | pose-tracker | display-monitor | ~60 Hz |
| `orientation` | pose-tracker | main-desktop, Unity | ~60 Hz |
| `state` | mock_state / session FSM | all apps | ~1 Hz |
| `motor` | main-desktop / Unity | mcu-bridge | on demand |

## Camera calibration

Intrinsic RMS target: < 0.5 px (acceptable < 1.5 px). Stereo RMS target: < 1.0 px (acceptable < 1.5 px). Calibration hash embedded in every `pose` message — mismatch triggers alert. See `docs/camera-calibration.md`.

## Docs

| Doc | What |
|---|---|
| `docs/runbook.md` | Launch guide, troubleshooting |
| `docs/camera-calibration.md` | Camera setup workflow |
| `docs/stabilo-platform-technical.pdf` | Full technical reference |
| `protocol/` | Message contracts |

## What to avoid

- Do not run `services/mocks/mock_pose.py` — pose-tracker mock backend covers the `pose` topic; running both causes competing duplicate messages.
- Do not re-add `com.apple.security.app-sandbox` to entitlements — breaks subprocess launching.
- Do not change the ZMQ proxy startup order — proxy must be first; ws-bridge last.
- Do not modify files under `legacy/` — archived prototypes.
