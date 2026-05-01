---
title: "Stabilo Platform — Technical Reference"
author: "Stabilo Engineering"
date: "May 2026"
geometry: "margin=2.5cm"
fontsize: 11pt
mainfont: "Helvetica Neue"
monofont: "JetBrains Mono"
monofontoptions: "Scale=0.82"
colorlinks: true
linkcolor: "black"
urlcolor: "NavyBlue"
header-includes:
  - \usepackage{fancyhdr}
  - \pagestyle{fancy}
  - \fancyhead[L]{\small Stabilo Platform}
  - \fancyhead[R]{\small \thepage}
  - \fancyfoot[C]{}
  - \usepackage{xcolor}
  - \definecolor{codebg}{RGB}{245,245,245}
  - \usepackage{mdframed}
  - \usepackage{booktabs}
  - \usepackage{longtable}
---

# 1. System Overview

Stabilo Platform is a medical rehabilitation system. A patient stands on a motorised balance platform while wearing a VR headset. Two cameras track body posture. A clinician on a mobile device observes balance metrics and controls the session remotely over Tailscale.

**High-level flow:**

```
[2× USB cameras] --> pose-tracker ─┐
                                    ├--> ZMQ proxy --> WebSocket bridge --> Flutter apps
[Balance platform MCU] -- USB --> mcu-bridge ─┘         └--> Unity VR game
```

There is no cloud. All processing runs on a single host machine. The doctor's phone reaches it over Tailscale (WireGuard tunnel).

![System architecture — components and communication paths](_diag_architecture.png){ width=100% }

---

# 2. Component Map

| Component | Technology | Role |
|---|---|---|
| `services/pose-tracker` | Python 3.11, OpenCV, ZMQ | Stereo 3D skeleton from two cameras |
| `services/mcu-bridge` | Python 3.11, pyserial, ZMQ | Serial <--> ZMQ translator for balance MCU |
| `services/zmq_ws_bridge.py` | Python, asyncio, websockets | ZMQ --> WebSocket for Flutter |
| `apps/main-desktop` | Flutter (macOS) | Session orchestrator, message log |
| `apps/display-monitor` | Flutter (macOS) | Live CoG dot + skeleton wireframe |
| `apps/doctor-mobile` | Flutter (macOS/iOS) | CoG dial + session controls |
| `apps/vr-game` | Unity + NetMQ | VR game, publishes game state |
| `firmware/platform-mcu` | ESP32-S3 / ESP-IDF | Load cells + motor driver |
| `libs/stabilo-bus-py` | Python | Shared bus helpers (Python consumers) |
| `libs/stabilo-bus-csharp` | C# | Shared bus helpers (Unity) |
| `libs/stabilo-bus-dart` | Dart | Shared bus helpers (Flutter) |
| `services/mocks/` | Python | Synthetic CoG and state for dev without hardware |

---

# 3. Architecture

## 3.1 Transport layers

Two tiers:

**Hot path — ZMQ XPUB/XSUB proxy (localhost)**

All telemetry and commands flow through a ZMQ proxy (`services/mocks/zmq_proxy.py`). Publishers connect to port 5550; subscribers connect to port 5551. Commands go in on 5560 and out on 5561. Latency: sub-millisecond. This is the primary bus.

**WebSocket bridge (localhost:8765)**

Flutter apps cannot use ZMQ. A bridge process subscribes to port 5551, decodes MessagePack, and re-publishes each message as a JSON frame over WebSocket. Flutter clients connect to `ws://localhost:8765`.

**Tailscale (remote doctor)**

The doctor's phone joins the same Tailscale network. The WebSocket bridge is reachable at the host's Tailscale IP on port 8765. No broker, no cloud.

## 3.2 Data flow

![Message flow — sequence across all components](_diag_message_flow.png){ width=100% }

## 3.3 Session state machine

![Session FSM — all states and transitions](_diag_session_fsm.png){ width=80% }

Transitions are driven by commands on the `session` topic. All apps observe session state changes; mcu-bridge enforces motor safety per state.

---

# 4. Services

## 4.1 pose-tracker

**Entry:** `pose_tracker/main.py`  
**Published topics:** `pose`, `orientation`  
**Consumes:** camera frames (V4L2/AVCapture), `calibration.json`

Pipeline per frame (target 60 fps):

1. `grab_sync(caps)` — simultaneous grab from both cameras
2. `backend.detect(frame)` --> `List[Keypoint2D]` per camera
3. `triangulate_keypoints(kps0, kps1, intrinsic0, intrinsic1, R, T)` --> `List[Keypoint3D]`
4. `compute_orientation(kps3d)` --> `OrientationResult`
5. `publisher.publish_skeleton(...)` and `publisher.publish_orientation(...)`

**Backends:**

| Name | Use case |
|---|---|
| `yolo` | Markerless, GPU recommended, requires `yolov8n-pose.pt` |
| `mediapipe` | Markerless, CPU, less accurate at range |
| `aruco` | ArUco markers on patient, deterministic, no GPU |
| `mock` | Synthetic COCO-17 skeleton, development without cameras |

**Calibration:** loaded from `calibration.json` at startup. SHA-256 hash embedded in every `pose` message — downstream clients can detect camera movement.

**Coordinate system:** triangulated 3D in camera-frame millimetres.  
`x` = lateral (positive right), `y` = vertical (positive up from camera height), `z` = depth (negative toward camera). Typical ranges: `x ∈ [−250, +250]`, `y ∈ [−1052, +618]` (ankle to nose), `z ≈ −2000` to `−4000`.

## 4.2 mcu-bridge

**Entry:** `mcu_bridge/main.py`  
**Published topics:** `cog`, `state`  
**Subscribes:** none (commands come via direct serial write from session logic)  
**Hardware:** ESP32-S3 via USB CDC at 115200 baud

Reads COBS-framed MessagePack from the serial port. Translates MCU timestamps to host epoch via `ClockSkewEstimator`. Sends a ping every 1 s. During a session, re-sends last `cmd` frame every 200 ms to satisfy the MCU's 250 ms watchdog.

Run without hardware:

```bash
services/mcu-bridge/.venv/bin/mcu-bridge --port mock
```

`MockSerialReader` generates a synthetic CoG at 60 Hz (Lissajous sway, ~10–14 min cycle).

## 4.3 zmq\_ws\_bridge

**File:** `services/zmq_ws_bridge.py`  
**Subscribes ZMQ:** `cog`, `pose`, `orientation`, `session`, `state` on port 5551  
**Serves WebSocket:** port 8765

Converts each ZMQ multipart frame:  
`[topic_bytes, msgpack_bytes]` --> JSON string `{"topic": "...", "data": {...}}`

Inbound JSON from WebSocket clients with `"topic": "session_cmd"` is forwarded to the ZMQ command channel on port 5560.

---

# 5. Applications

## 5.1 display-monitor (Flutter, macOS)

Connects to `ws://localhost:8765`. Renders:

- White dot on black canvas — CoG position (updated from `cog` topic)
- Green COCO-17 skeleton wireframe (updated from `pose` topic)
- Session state badge in top bar (from `session` topic)

CoG dot position maps `x ∈ [−0.3, +0.3] m` and `y ∈ [−0.3, +0.3] m` to canvas coordinates.

Skeleton mapping from camera-frame mm to normalised screen [0, 1]:

```
screen_x = (x_mm / 250.0) × 0.4 + 0.5
screen_y = (618.0 − y_mm) / 1670.0 × 0.9 + 0.05
```

## 5.2 doctor-mobile (Flutter, macOS/iOS)

Connects to `ws://localhost:8765` (or host Tailscale IP:8765 from phone).

- Connection status bar (green/red)
- CoG dial showing lateral/anterior balance
- Start / Pause / Stop / E-STOP session controls
- Commands sent as JSON over WebSocket --> forwarded to ZMQ by the bridge

## 5.3 main-desktop (Flutter, macOS)

Session orchestrator with two tabs in a `NavigationRail`:

**Session tab** — existing session controls:

- Session FSM current state
- Live message log (all ZMQ topics)
- Program/game selector

**Setup tab** — two panels side by side:

*Backend Services (left, 320 px):*

Six service rows: ZMQ Proxy, Mock CoG, Mock State, MCU Bridge, Pose Tracker, WS Bridge. Each row shows a status dot (grey/blue/green/orange/red), Start/Stop button, and an expandable live stdout log. **Start All** launches all six in the correct runbook order with ready-line detection between steps. **Stop All** sends SIGINT in reverse order.

*Camera Calibration (right, scrollable):*

Five collapsible cards — Generate Board, Camera 0 Intrinsic, Camera 1 Intrinsic, Stereo, Verify. Each card wraps the `pose-calibrate` CLI: path fields with OS file-picker dialogs, camera index inputs, auto-delay slider (0 = manual SPACE / Q, 0.5–5 s = automatic capture), Run/Stop button, status chip showing RMS on completion, and a live terminal log. The Verify card renders a structured table parsed from `pose-calibrate verify` stdout.

Key implementation files:

| File | Role |
|---|---|
| `lib/services/process_runner.dart` | `Process.start` wrapper; merges stdout+stderr; `PYTHONUNBUFFERED=1` |
| `lib/services/repo_paths.dart` | Walks up 8 levels from `Directory.current` to locate venv binaries |
| `lib/state/calibration_state.dart` | ChangeNotifier; per-step status, RMS parsing, output path tracking |
| `lib/state/services_state.dart` | ChangeNotifier; 6 service entries, startAll/stopAll orchestration |
| `lib/widgets/calibration_panel.dart` | Calibration wizard UI |
| `lib/widgets/services_panel.dart` | Service launcher UI |

macOS app sandbox is **disabled** in entitlements (internal tool, not distributed via App Store). `Process.start` can launch any binary on disk.

## 5.4 Unity VR Game (`apps/vr-game`)

Uses `StabiloBusClient` (C#, `Packages/com.stabilo.bus`).

- **Subscribes:** `cog`, `pose`, `orientation`, `session`
- **Publishes:** `game` topic (scene, score, level, status)
- `StabiloBusClient.Poll()` must be called from `Update()` to dispatch events on the main thread.
- Background thread handles ZMQ receive; actions are enqueued to `ConcurrentQueue<Action>` and drained by `Poll()`.

---

# 6. Firmware (ESP32-S3)

**Source:** `firmware/platform-mcu/src/`

| File | Purpose |
|---|---|
| `main.c` | App entry, FreeRTOS tasks, HX711 read loop, session state |
| `cog.c` | Load-cell CoG math (ported from legacy .NET prototype) |
| `protocol.c` | COBS encode/decode, MessagePack frame builder |
| `cobs.c` | Consistent Overhead Byte Stuffing |

**Pin assignments:**

| Function | GPIO |
|---|---|
| HX711 TL DAT/CLK | 4 / 5 |
| HX711 TR DAT/CLK | 6 / 7 |
| HX711 BL DAT/CLK | 8 / 9 |
| HX711 BR DAT/CLK | 10 / 11 |
| E-stop (NC, active-low) | 0 |
| Motor PWM ch0–ch3 | 12–15 |

**Safety:** Hardware e-stop on GPIO 0 cuts motor PWM in ISR, independent of USB. Watchdog cuts motors if no `cmd` frame in 250 ms during a session.

---

# 7. Message Contracts

All messages are **MessagePack** on the ZMQ bus; the WebSocket bridge re-encodes them as **JSON**. Common envelope fields present in every message:

| Field | Type | Description |
|---|---|---|
| `v` | int | Protocol version (currently 1) |
| `ts` | int | Unix microseconds (host clock) |
| `src` | string | Source service name |

## 7.1 `cog`

Published by: `mcu-bridge`  
Rate: 60 Hz

| Field | Type | Description |
|---|---|---|
| `x` | float | Lateral CoG, metres (−0.3 … +0.3) |
| `y` | float | Anterior CoG, metres (−0.3 … +0.3) |
| `z` | float | Always 0.0 (not used) |
| `weight_kg` | float | Total platform weight |
| `sensors` | float[4] | Individual load cell readings kg |
| `tared` | bool | True after a successful tare |

## 7.2 `pose`

Published by: `pose-tracker`  
Rate: up to 60 Hz (frame rate limited)

| Field | Type | Description |
|---|---|---|
| `backend` | string | `yolo` / `aruco` / `mediapipe` / `mock` |
| `calib_hash` | string | SHA-256 of `calibration.json` (8 hex chars) |
| `frame_id` | int | Monotonic counter |
| `cam_ts` | int | Camera capture timestamp (µs) |
| `kps` | array | Array of keypoints |

Each keypoint in `kps` is a 5-element array `[id, x_mm, y_mm, z_mm, conf]`.

COCO-17 keypoint IDs: 0=nose, 1=left eye, 2=right eye, 3=left ear, 4=right ear, 5=left shoulder, 6=right shoulder, 7=left elbow, 8=right elbow, 9=left wrist, 10=right wrist, 11=left hip, 12=right hip, 13=left knee, 14=right knee, 15=left ankle, 16=right ankle.

## 7.3 `orientation`

Published by: `pose-tracker`  
Rate: same as `pose`

| Field | Type | Description |
|---|---|---|
| `qw`, `qx`, `qy`, `qz` | float | Torso orientation quaternion |
| `lean` | float | Forward lean angle, degrees |
| `twist` | float | Axial rotation, degrees |
| `conf` | float | Confidence 0–1 |
| `frame_id` | int | Matches corresponding `pose` frame |

## 7.4 `state`

Published by: `mcu-bridge`  
Rate: ~1 Hz

| Field | Type | Description |
|---|---|---|
| `status` | string | `ok` / `fault` / `estop` |
| `fps` | float | Measured CoG publish rate |
| `errors` | string[] | Active MCU error codes |
| `metrics` | object | `{"rtt_us": int}` |

## 7.5 `session`

Published by: `main-desktop` or `doctor-mobile`  
Rate: on change

| Field | Type | Description |
|---|---|---|
| `session_id` | string | UUID |
| `state` | string | FSM state (see §3.3) |
| `program_id` | string | Selected exercise program |

## 7.6 `game`

Published by: Unity VR game  
Rate: ~10 Hz during active session

| Field | Type | Description |
|---|---|---|
| `scene` | string | Active Unity scene name |
| `score` | int | Session score |
| `level` | int | Difficulty level |
| `status` | string | `playing` / `paused` / `complete` |

## 7.7 MCU serial protocol (upstream only)

COBS-framed MessagePack over USB CDC at 115200 baud, 8N1.

Frames from MCU to host:

| `kind` | Fields | Description |
|---|---|---|
| `mcu_ready` | `fw_version`, `caps[]` | Sent on power-up / USB connect |
| `cog` | `x`, `y`, `weight_kg`, `sensors[4]`, `tared`, `ts` | 60 Hz telemetry |
| `state` | `status`, `errors[]` | Periodic health report |
| `pong` | `seq`, `ts` | Response to ping |
| `estop` | `reason` | Hardware e-stop triggered |

Frames from host to MCU:

| `kind` | Fields | Description |
|---|---|---|
| `hello` | `version` | Handshake on connect |
| `ping` | `seq`, `ts` | Round-trip latency probe |
| `cmd` | `ch[4]`, `ts` | Motor channel values (−1.0 … +1.0) |
| `estop` | `reason` | Soft e-stop from software |
| `tare` | — | Zero load cells |

---

# 8. Installation

## 8.1 Prerequisites

- Python 3.11+
- Flutter 3.x with macOS desktop enabled (`flutter config --enable-macos-desktop`)
- ESP-IDF 5.1+ (firmware only)
- Unity 2022.3 LTS + OpenXR package (VR game only)
- NetMQ 4.x DLLs in `apps/vr-game/Assets/Plugins/` (Unity only)

## 8.2 Python services

Run once after cloning:

```bash
cd services/mcu-bridge   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ../..
cd services/pose-tracker && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ../..
cd libs/stabilo-bus-py   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" \
                         && .venv/bin/pip install websockets && cd ../..
cd services/mocks        && python3 -m venv .venv && .venv/bin/pip install pyzmq msgpack \
                         && .venv/bin/pip install -e ../../libs/stabilo-bus-py && cd ../..
```

## 8.3 Flutter apps

```bash
cd apps/display-monitor && flutter pub get && cd ../..
cd apps/doctor-mobile   && flutter pub get && cd ../..
cd apps/main-desktop    && flutter pub get && cd ../..
```

## 8.4 Firmware

```bash
. $IDF_PATH/export.sh
cd firmware/platform-mcu
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

Set `HX711_ZERO_OFFSET` and `HX711_COUNTS_PER_KG` in `main.c` before flashing (see `firmware/platform-mcu/README.md`).

---

# 9. Running

## 9.1 Mock mode (no hardware) — GUI

Launch main-desktop from the repo root, then use the Setup tab:

```bash
cd apps/main-desktop && flutter run -d macos
```

In the app: **Setup --> Backend Services --> Start All**. All 6 services start in order. Then launch the other Flutter apps:

```bash
cd apps/display-monitor && flutter run -d macos
cd apps/doctor-mobile   && flutter run -d macos
```

## 9.2 Mock mode — manual terminals

If running without main-desktop (e.g. CI or scripts):

```bash
# 1. ZMQ proxy (must be first)
libs/stabilo-bus-py/.venv/bin/python services/mocks/zmq_proxy.py

# 2. Mock sensors
services/mocks/.venv/bin/python services/mocks/mock_cog.py &
services/mocks/.venv/bin/python services/mocks/mock_state.py &

# 3. MCU bridge (mock serial)
services/mcu-bridge/.venv/bin/mcu-bridge --port mock

# 4. Pose tracker (mock cameras)
services/pose-tracker/.venv/bin/pose-tracker \
  --calib services/pose-tracker/mock_calib.json \
  --cameras mock --backend mock

# 5. WebSocket bridge
libs/stabilo-bus-py/.venv/bin/python services/zmq_ws_bridge.py
```

> Do not run `mock_pose.py` — the pose-tracker mock backend already covers the `pose` topic.

## 9.3 Real hardware mode

## 9.4 Real hardware mode

```bash
# Pose tracker with real cameras (after calibration — see §10)
services/pose-tracker/.venv/bin/pose-tracker \
  --calib calibration.json --cameras 0 1 --backend aruco

# MCU bridge with real ESP32-S3
services/mcu-bridge/.venv/bin/mcu-bridge --port /dev/tty.usbmodem*
```

Everything else (proxy, ws-bridge, Flutter apps) is identical to mock mode.

## 9.5 Stop everything

```bash
lsof -ti tcp:5550,5551,5560,5561,8765 | xargs kill -9 2>/dev/null
pkill -f "zmq_proxy|mock_cog|mock_state|mcu-bridge|pose-tracker|zmq_ws_bridge" 2>/dev/null
```

---

# 10. Camera Calibration

One-time procedure per camera installation. Redo if cameras are moved.

**Preferred method:** Use the **Setup tab --> Camera Calibration panel** in main-desktop. It wraps all CLI steps with file-picker dialogs, RMS status chips, and live output logs.

**Requirements:** ChArUco board (7×5 squares, 40 mm per square), both cameras in final positions.

```bash
cd services/pose-tracker

# Generate and print board (measure one square = 40 mm ±1 mm after printing)
.venv/bin/pose-calibrate generate-board --output charuco_board.png --dpi 150

# Step 1 — intrinsic calibration, one camera at a time
# Press SPACE to capture frame (green corners = board detected), Q to finish
# Capture 20+ frames covering corners, edges, centre; tilt ±30°
.venv/bin/pose-calibrate intrinsic --camera 0 --output calib_cam0.json
.venv/bin/pose-calibrate intrinsic --camera 1 --output calib_cam1.json

# Step 2 — stereo calibration (both cameras simultaneously)
# Hold board so both cameras see it; SPACE to capture, Q to finish; 20+ frames
.venv/bin/pose-calibrate stereo \
  --cam0 calib_cam0.json --cam1 calib_cam1.json \
  --cameras 0 1 --output calibration.json

# Step 3 — verify
.venv/bin/pose-calibrate verify --calib calibration.json
```

Quality thresholds: intrinsic RMS < 0.5 px (excellent), < 1.5 px (acceptable). Stereo RMS < 1.0 px (excellent), < 1.5 px (acceptable). Redo if above 1.5 px.

Camera placement: baseline 120–200 mm, working distance 2–4 m, height 1.0–1.4 m, same model/resolution for both cameras.

---

# 11. Testing

## 11.1 Smoke test

Requires proxy and at least one publisher running (mock mode):

```bash
libs/stabilo-bus-py/.venv/bin/python services/smoke_test.py
```

Tests:
1. All four topics (`cog`, `pose`, `orientation`, `state`) received within 2 s
2. `cog` latency p95 ≤ 50 ms across 20 bursts
3. MessagePack decode integrity (all required fields present)

Expected output:

```
Test 1: topic delivery ... PASS
Test 2: cog latency p95 ≤ 50 ms (20 bursts) ... PASS  p50=0.3 ms  p95=0.6 ms
Test 3: msgpack decode integrity ... PASS

SMOKE TEST: PASSED
```

## 11.2 Python unit tests

```bash
cd services/pose-tracker && .venv/bin/pytest -q   # 31 tests
cd services/mcu-bridge   && .venv/bin/pytest -q   # 48 tests
```

## 11.3 Unity tests (NUnit)

Open Unity Editor --> Window --> General --> Test Runner --> Run All.  
`MessageDecoderTests.cs` covers: DecodeC og, DecodePose, DecodeOrientation, DecodeSession, EncodeGameState — 11 tests.

## 11.4 Live rate check

```bash
libs/stabilo-bus-py/.venv/bin/python - <<'EOF'
import zmq, msgpack, time
ctx = zmq.Context()
sub = ctx.socket(zmq.SUB)
sub.connect("tcp://127.0.0.1:5551")
for t in [b"cog", b"pose", b"orientation", b"state"]:
    sub.setsockopt(zmq.SUBSCRIBE, t)
sub.setsockopt(zmq.RCVTIMEO, 200)
counts = {}
t0 = time.time()
while time.time() - t0 < 3.0:
    try:
        t, _ = sub.recv_multipart()
        k = t.decode()
        counts[k] = counts.get(k, 0) + 1
    except zmq.Again:
        pass
elapsed = time.time() - t0
for k, n in sorted(counts.items()):
    print(f"  {k:14s} {n/elapsed:.1f} fps")
sub.close(linger=0); ctx.term()
EOF
```

Expected in mock mode: `cog ~60 fps`, `pose ~60 fps`, `orientation ~60 fps`, `state ~1 fps`.

---

# 12. Latency Budget

| Segment | Target | Notes |
|---|---|---|
| MCU --> mcu-bridge | < 5 ms | USB CDC, COBS decode |
| mcu-bridge --> ZMQ proxy | < 1 ms | loopback TCP |
| ZMQ proxy --> subscriber | < 1 ms | loopback TCP |
| ZMQ --> WebSocket bridge | < 2 ms | async queue drain |
| WebSocket --> Flutter render | < 16 ms | 60 fps render loop |
| **Total CoG --> display** | **< 25 ms** | |
| Pose tracker frame | ~16 ms | 60 fps cap |
| Triangulation | < 2 ms | NumPy, CPU |
| **Total camera --> display** | **< 50 ms** | |

Measured smoke test p95 loopback: 0.6 ms.

---

# 13. Repository Layout

```
stabilo-platform-dev/
├-- apps/
│   ├-- display-monitor/     Flutter macOS — CoG + skeleton display
│   ├-- doctor-mobile/       Flutter macOS/iOS — clinician controls
│   ├-- main-desktop/        Flutter macOS — session orchestrator
│   └-- vr-game/             Unity — VR rehabilitation game
├-- services/
│   ├-- pose-tracker/        Python — stereo 3D pose estimation service
│   ├-- mcu-bridge/          Python — ESP32-S3 serial <--> ZMQ
│   ├-- mocks/               Python — synthetic publishers for development
│   ├-- zmq_ws_bridge.py     Python — ZMQ --> WebSocket for Flutter
│   └-- smoke_test.py        Integration smoke test
├-- firmware/
│   └-- platform-mcu/        ESP-IDF C — ESP32-S3 firmware
├-- libs/
│   ├-- stabilo-bus-py/      Python shared bus library
│   ├-- stabilo-bus-csharp/  C# shared bus library (Unity)
│   └-- stabilo-bus-dart/    Dart shared bus library (Flutter)
└-- docs/
    ├-- runbook.md           Step-by-step launch guide
    ├-- camera-calibration.md  Camera setup workflow
    └-- stabilo-platform-technical.md  This document
```
