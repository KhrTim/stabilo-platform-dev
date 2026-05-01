# Stabilo Platform — Runbook

## First-time setup (run once after cloning)

Run once after cloning the repo.

```bash
cd stabilo-platform-dev

# Python venvs
cd services/mcu-bridge   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ../..
cd services/pose-tracker && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && cd ../..
cd libs/stabilo-bus-py   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && \
                            .venv/bin/pip install websockets && cd ../..

# Mock publishers venv
cd services/mocks && python3 -m venv .venv && .venv/bin/pip install --upgrade pip && \
                     .venv/bin/pip install pyzmq msgpack && \
                     .venv/bin/pip install -e ../../libs/stabilo-bus-py && cd ../..

# Flutter apps
cd apps/display-monitor && flutter pub get && cd ../..
cd apps/doctor-mobile   && flutter pub get && cd ../..
cd apps/main-desktop    && flutter pub get && cd ../..
```

---

## Running in development (no hardware)

### Option A — GUI (preferred)

Launch main-desktop from the repo root:

```bash
cd apps/main-desktop && flutter run -d macos
```

In the app:
1. Click **Setup** in the left navigation rail.
2. Click **Start All** in the *Backend Services* panel.
3. All 6 services start in the correct order. Status dots turn green.
4. Switch back to **Session** to run a session.

To stop everything: click **Stop All** in the Setup → Backend Services panel.

---

### Option B — Manual terminals (6 terminals)

Open **6 terminals** from the repo root, run one command per terminal in order.

### Terminal 1 — ZMQ proxy

```bash
cd stabilo-platform-dev
libs/stabilo-bus-py/.venv/bin/python services/mocks/zmq_proxy.py
```

Binds ports 5550/5551 (telemetry) and 5560/5561 (commands). Must be first.

### Terminal 2 — Mock sensors

```bash
cd stabilo-platform-dev

# CoG (60 Hz, slow Lissajous sway)
services/mocks/.venv/bin/python services/mocks/mock_cog.py &

# State heartbeat (1 Hz)
services/mocks/.venv/bin/python services/mocks/mock_state.py &

wait
```

> **Do not run `mock_pose.py`** — pose-tracker's mock backend covers that topic.

### Terminal 3 — MCU bridge (mock serial)

```bash
cd stabilo-platform-dev
services/mcu-bridge/.venv/bin/mcu-bridge --port mock
```

Publishes `cog` topic at 60 Hz via simulated load cells.

### Terminal 4 — Pose tracker (mock cameras)

```bash
cd stabilo-platform-dev
services/pose-tracker/.venv/bin/pose-tracker \
  --calib services/pose-tracker/mock_calib.json \
  --cameras mock \
  --backend mock
```

Generates a synthetic 17-keypoint COCO skeleton through the real triangulation pipeline at 60 fps. Publishes `pose` and `orientation` topics.

### Terminal 5 — WebSocket bridge

```bash
cd stabilo-platform-dev
libs/stabilo-bus-py/.venv/bin/python services/zmq_ws_bridge.py
```

Subscribes to ZMQ on port 5551 and re-publishes all messages as JSON over WebSocket on `ws://localhost:8765`. Flutter apps connect here.

### Terminal 6 — Flutter apps

Run each in a separate terminal (or as background jobs):

```bash
cd stabilo-platform-dev/apps/display-monitor && flutter run -d macos
cd stabilo-platform-dev/apps/doctor-mobile   && flutter run -d macos
cd stabilo-platform-dev/apps/main-desktop    && flutter run -d macos
```

---

## One-shot start script

Alternatively, run everything from a single terminal:

```bash
cd stabilo-platform-dev

# Kill any leftovers
lsof -ti tcp:5550,5551,5560,5561,8765 | xargs kill -9 2>/dev/null
pkill -f "zmq_proxy|mock_cog|mock_state|mcu-bridge|pose-tracker|zmq_ws_bridge" 2>/dev/null
pkill -f "display_monitor|doctor_mobile|main_desktop" 2>/dev/null
sleep 1

# Backend
libs/stabilo-bus-py/.venv/bin/python services/mocks/zmq_proxy.py &
sleep 0.5
services/mocks/.venv/bin/python services/mocks/mock_cog.py &
services/mocks/.venv/bin/python services/mocks/mock_state.py &
services/mcu-bridge/.venv/bin/mcu-bridge --port mock &
services/pose-tracker/.venv/bin/pose-tracker \
  --calib services/pose-tracker/mock_calib.json \
  --cameras mock --backend mock &
sleep 1
libs/stabilo-bus-py/.venv/bin/python services/zmq_ws_bridge.py &
sleep 2

# Flutter apps (stagger launches to avoid resource contention)
(cd apps/display-monitor && flutter run -d macos) &
sleep 12
(cd apps/doctor-mobile   && flutter run -d macos) &
sleep 12
(cd apps/main-desktop    && flutter run -d macos) &

echo "All started. Ctrl+C kills flutter runners but leaves backends."
wait
```

---

## Stop everything

```bash
lsof -ti tcp:5550,5551,5560,5561,8765 | xargs kill -9 2>/dev/null
pkill -f "zmq_proxy|mock_cog|mock_state|mcu-bridge|pose-tracker|zmq_ws_bridge" 2>/dev/null
pkill -f "display_monitor|doctor_mobile|main_desktop" 2>/dev/null
```

---

## Verify it's working

### Quick smoke test (no UI needed)

```bash
libs/stabilo-bus-py/.venv/bin/python services/smoke_test.py
```

Expected output:
```
Test 1: topic delivery ... PASS
Test 2: cog latency p95 ≤ 50 ms (20 bursts) ... PASS  p50=0.3 ms  p95=0.6 ms
Test 3: msgpack decode integrity ... PASS

SMOKE TEST: PASSED
```

### Check live message rates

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
    print(f"  {k:12s} {n/elapsed:.1f} fps")
sub.close(linger=0); ctx.term()
EOF
```

Expected:
```
  cog          ~60 fps
  orientation  ~60 fps
  pose         ~60 fps
  state        ~1 fps
```

---

## What you see

| Window | Shows |
|--------|-------|
| **display-monitor** | Black canvas — white CoG dot tracing a slow figure-8; green COCO-17 skeleton wireframe swaying slowly; session state badge top bar |
| **doctor-mobile** | Connection status bar (connected); CoG dial moving; Start / Pause / Stop / E-STOP session controls |
| **main-desktop** | Session FSM state; live message log; program selector |

The skeleton and CoG sway with a period of ~10 minutes — slow enough to observe clearly.

---

## Running with real hardware

### Real cameras — calibration

**Preferred: use the GUI.** Open main-desktop → Setup tab → Camera Calibration panel. Work through the five steps (Generate Board → Camera 0 Intrinsic → Camera 1 Intrinsic → Stereo → Verify). Each step shows live output and RMS in the card.

**CLI alternative:**

```bash
cd services/pose-tracker
.venv/bin/pose-calibrate intrinsic --camera 0 --output calib_cam0.json
.venv/bin/pose-calibrate intrinsic --camera 1 --output calib_cam1.json
.venv/bin/pose-calibrate stereo \
  --cam0 calib_cam0.json --cam1 calib_cam1.json \
  --output calibration.json
.venv/bin/pose-calibrate verify --calib calibration.json
```

See `docs/camera-calibration.md` for full workflow and quality thresholds.

### Starting services with real hardware

In the Setup tab, the service rows accept edits through the log panel. For real hardware, start services manually (CLI) with the appropriate flags:

```bash
# Real MCU
services/mcu-bridge/.venv/bin/mcu-bridge --port /dev/tty.usbmodem*

# Real cameras (replace mock backend)
services/pose-tracker/.venv/bin/pose-tracker \
  --calib calibration.json --cameras 0 1 --backend aruco
```

### Real MCU (ESP32-S3)

```bash
# Flash firmware first — see firmware/platform-mcu/README.md
cd services/mcu-bridge
.venv/bin/mcu-bridge --port /dev/tty.usbmodem*
```

Replace the mock-serial bridge with this once the ESP32 is connected via USB.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: zmq` in mocks | `services/mocks/.venv/bin/pip install pyzmq msgpack` |
| `Address already in use` on port 5550 | `lsof -ti tcp:5550 \| xargs kill -9` |
| Flutter apps: `Connection failed (errno=1)` | macOS sandbox — check `macos/Runner/DebugProfile.entitlements` has `com.apple.security.network.client = true` |
| Skeleton not visible in display-monitor | Check WS bridge is running on port 8765; check pose-tracker is publishing (`pose` topic in verify script above) |
| CoG and skeleton both fast/competing | `mock_pose.py` accidentally running — `pkill -f mock_pose` |
| Flutter app won't launch (no macOS dir) | `cd apps/doctor-mobile && flutter create --platforms=macos .` |
| main-desktop Setup tab shows "Cannot locate repo root" | App must be launched from within the repo tree. Use `flutter run -d macos` from `apps/main-desktop/`. |
| Start All button — service stays orange (starting) | Check log in that row. Usually means venv not set up — run first-time setup commands above. |
| Calibration card Run button disabled | Another calibration step is already running. Stop it first. |
