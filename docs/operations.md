# Stabilo Platform — Operations Guide

## Architecture

```mermaid
graph TB
    subgraph main_computer["Main Computer (localhost)"]
        direction TB

        subgraph hot["Hot Path — ZeroMQ loopback (≤30 ms p95)"]
            PROXY_T["ZMQ Proxy\ntelemetry\n5550→5551"]
            PROXY_C["ZMQ Proxy\ncommands\n5560→5561"]
        end

        MCU_B["mcu-bridge\n(Python)\nserial ↔ ZMQ"]
        POSE["pose-tracker\n(Python)\n2 cams → 3D skeleton"]
        MAIN["main-desktop\n(Flutter)\norchestrator + FSM"]
        DISP["display-monitor\n(Flutter)\nCoG reticle + skeleton"]
        UNITY["vr-game\n(Unity)\nOpenXR + bus client"]

        MCU_B -->|"cog (100 Hz)"| PROXY_T
        POSE  -->|"pose (30 Hz)\norientation (30 Hz)"| PROXY_T
        MAIN  -->|"session"| PROXY_T
        PROXY_T -->|sub| DISP
        PROXY_T -->|sub| UNITY
        PROXY_T -->|sub| MAIN
        UNITY  -->|"game/state"| PROXY_C
        MAIN   -->|"platform/cmd"| PROXY_C
        PROXY_C -->|sub| MCU_B
    end

    subgraph hardware["Hardware"]
        MCU["Platform MCU\n(ESP32-S3)\nload cells + motors\nhardware e-stop"]
        CAMS["2× USB Cameras"]
        HMD["VR Headset\n(OpenXR)"]
    end

    subgraph remote["Remote (Tailscale)"]
        BROKER["Mosquitto\nMQTT broker"]
        DOCTOR["doctor-mobile\n(Flutter)\nprogram select\nCoG dial\nstart/stop"]
    end

    MCU_B <-->|"COBS+MsgPack\nUSB CDC"| MCU
    POSE  <-->|"USB"| CAMS
    UNITY <-->|"OpenXR"| HMD
    MAIN  <-->|"MQTT\nTailscale"| BROKER
    BROKER <-->|"MQTT\nTailscale"| DOCTOR
```

### Transport tiers

| Tier | Protocol | Ports | Latency | Used for |
|------|----------|-------|---------|----------|
| Hot path | ZeroMQ XPUB/XSUB | 5550–5561 | ≤ 30 ms p95 | pose, CoG, MCU commands, game state |
| Cold path | MQTT over Tailscale | 1883 | ≤ 500 ms | doctor controls, session telemetry |
| MCU serial | COBS + MessagePack | USB CDC | ≤ 10 ms | raw load cells, motor commands |

### Hot-path topics

| Topic | Publisher | Hz | Payload |
|-------|-----------|----|---------|
| `cog` | mcu-bridge | 100 | x/y metres, weight_kg, sensors[4], tared |
| `pose` | pose-tracker | 30 | 17 COCO keypoints (x/y/z metres, conf) |
| `orientation` | pose-tracker | 30 | quaternion, lean/twist radians, conf |
| `session` | main-desktop | on change | FSM state, session_id, program_id |
| `game` | vr-game | on change | scene, score, level, status |
| `platform/cmd` | main-desktop | 50 | motor targets (x/y mm, mode) |

### Session state machine

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> setup : doctor selects program
    setup --> calibrate : calibration missing/stale
    setup --> ready : calibration valid
    calibrate --> ready : calibration complete
    ready --> run : doctor starts
    run --> paused : doctor pause / watchdog
    paused --> run : doctor resume
    run --> end : doctor ends / score complete
    paused --> end : doctor ends
    end --> idle : acknowledged

    run --> fault : service error
    paused --> fault : service error
    ready --> fault : service error
    fault --> idle : operator reset

    run --> estop : e-stop button
    paused --> estop : e-stop button
    fault --> estop : e-stop button
    ready --> estop : e-stop button
    estop --> idle : full reset
```

---

## Launch sequence

### Prerequisites

```bash
# Python venvs (one-time setup)
cd services/mcu-bridge   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
cd services/pose-tracker && python3 -m venv .venv && .venv/bin/pip install -e ".[dev,yolo]"
cd libs/stabilo-bus-py   && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"

# Flutter (one-time)
cd apps/display-monitor && flutter pub get
cd apps/doctor-mobile   && flutter pub get
cd apps/main-desktop    && flutter pub get
```

### Development mode (no hardware)

Open 4 terminals from the repo root:

```bash
# Terminal 1 — bus (ZMQ proxy + synthetic sensors)
bash services/mocks/run_all_mocks.sh

# Terminal 2 — CoG + skeleton display
cd apps/display-monitor && flutter run -d macos

# Terminal 3 — doctor controls
cd apps/doctor-mobile && flutter run -d macos

# Terminal 4 — (optional) Unity: open apps/vr-game in Unity 2022.3+ and press Play
```

Smoke-test without any UI:
```bash
libs/stabilo-bus-py/.venv/bin/python services/smoke_test.py
```

### Production mode (real hardware)

```bash
# Terminal 1 — ZMQ proxy (main-desktop embeds this in prod; run standalone for dev)
libs/stabilo-bus-py/.venv/bin/python services/mocks/zmq_proxy.py

# Terminal 2 — MCU bridge (ESP32 plugged in via USB)
cd services/mcu-bridge
.venv/bin/mcu-bridge --port /dev/tty.usbmodem* --zmq-pub tcp://127.0.0.1:5550

# Terminal 3 — pose tracker (both cameras connected)
cd services/pose-tracker
.venv/bin/pose-tracker --calib calibration.json --zmq-pub tcp://127.0.0.1:5550

# Terminal 4 — display monitor
cd apps/display-monitor && flutter run -d macos

# Terminal 5 — doctor mobile (on Mac for testing, or deploy to phone)
cd apps/doctor-mobile && flutter run -d <device-id>
```

---

## Operating a session

### Normal flow

1. **Doctor opens app** → connects to MQTT broker over Tailscale → status shows `idle`
2. **Select program** → tap program name → state moves to `setup`
   - main-desktop validates: services online? calibration fresh?
3. **Calibrate** (first run or recal) → state enters `calibrate`
   - Patient steps off platform
   - Pose tracker runs ChArUco calibration sequence (both cameras)
   - Tare load cells via doctor app → state moves to `ready`
4. **Patient steps on** → CoG reticle moves live on display monitor
5. **Start** → doctor taps Start → state `run`
   - VR game launches scene, platform motion enabled
6. **During session** → doctor sees CoG drift dial + skeleton wireframe
   - Pause/Resume available at any time
   - Platform returns to neutral on pause
7. **End session** → doctor taps End → state `end` → returns to `idle`

### Emergency stop

- **Hardware button** (on platform) — cuts motor PWM in MCU ISR, independent of software
- **Doctor app** — red E-STOP button → MQTT `platform/estop` → state `estop`
- **Recovery** — power-cycle MCU, tap Reset in doctor app → state `idle`

### Calibration

```bash
# Intrinsic (each camera individually, one-time)
pose-calibrate intrinsic --cam 0 --out calib_cam0.json
pose-calibrate intrinsic --cam 1 --out calib_cam1.json

# Stereo (both cameras, after intrinsic)
pose-calibrate stereo --cam0 calib_cam0.json --cam1 calib_cam1.json --out calibration.json

# Verify
pose-calibrate verify --calib calibration.json
```

Calibration file hash is embedded in every `pose` message as `calib_hash`. If the hash doesn't match the running calibration, main-desktop flags a fault.

### Running unit tests

```bash
cd libs/stabilo-bus-py   && .venv/bin/pytest -q   # 30 tests
cd services/pose-tracker && .venv/bin/pytest -q   # 31 tests
cd services/mcu-bridge   && .venv/bin/pytest -q   # 48 tests
```

---

## Repo layout

```
stabilo-platform-dev/
├── apps/
│   ├── main-desktop/      Flutter orchestrator (session FSM, hot↔cold bridge)
│   ├── doctor-mobile/     Flutter mobile (program select, CoG dial, e-stop)
│   ├── display-monitor/   Flutter desktop (CoG reticle + skeleton wireframe)
│   └── vr-game/           Unity project (OpenXR + com.stabilo.bus package)
│       └── Packages/com.stabilo.bus/   C# ZMQ client, typed message structs
├── services/
│   ├── pose-tracker/      Python: 2 cams → 3D skeleton → ZMQ
│   ├── mcu-bridge/        Python: ESP32 serial → ZMQ
│   └── mocks/             Synthetic publishers for dev (no hardware needed)
├── firmware/
│   └── platform-mcu/      ESP32-S3 (HX711 load cells, LEDC motor PWM, e-stop ISR)
├── libs/
│   ├── stabilo-bus-py/    Python bus client (pyzmq + paho-mqtt)
│   ├── stabilo-bus-dart/  Dart bus client (Flutter apps)
│   └── stabilo-bus-csharp/ C# bus client (Unity — hand-rolled MsgPack, no deps)
├── protocol/              Canonical wire contracts (read before touching messages)
│   ├── hot-path.md        ZMQ topics, frame format, latency budget
│   ├── cold-path.md       MQTT topics, JSON schemas
│   ├── session-fsm.md     State machine + triggers
│   ├── mcu-serial.md      COBS framing + MCU message spec
│   └── schemas/           JSON Schema (cold) + MsgPack schemas (hot)
├── infra/                 Mosquitto config, Tailscale setup doc
├── docs/                  This file, original brief, hand-drawn scheme
└── legacy/                Archived prototypes — DO NOT EDIT
    ├── LibraAppCsharp/    Wii Balance Board prototype (CoG math reference)
    └── Stabile-pose/      Pose experiments (Python core was ported to services/)
```

---

## Future steps (Phase 5)

### Must-have before patient use

| Item | Notes |
|------|-------|
| **Reconnect logic** | mcu-bridge + pose-tracker must auto-reconnect ZMQ on broker restart without manual intervention |
| **Service health watchdog** | main-desktop detects stale `state` heartbeat (>3 s) → `fault`; currently wired in FSM but not enforced |
| **Session recording** | Log all hot-path messages to SQLite during `run`; flush on `end`; replay from log for review |
| **MCU watchdog enforcement** | 250 ms `cmd` timeout already in firmware → verify motors go neutral in integration test |
| **End-to-end latency test** | Instrument CoG→display ≤50 ms and pose→game ≤100 ms with real hardware on bench |

### Should-have

| Item | Notes |
|------|-------|
| **TLS / auth on MQTT** | Tailscale WireGuard already encrypts the tunnel — add mTLS on broker for defence in depth |
| **Calibration staleness check** | `calib_hash` mismatch → auto-trigger recalibration instead of fault |
| **Doctor app on Android/iOS** | Currently developed on macOS desktop; needs device build + Tailscale profile |
| **Pose tracker GPU** | YOLO on CPU ~15 fps; add CUDA/Metal path for ≥30 fps on laptop |
| **Platform CoG → game coupling** | main-desktop policy: map `platform/cog` drift to `platform/cmd` targets for closed-loop balance training |

### Open hardware decisions

| Decision | Options | Needed before |
|----------|---------|--------------|
| Motor type | Servo (simple, limited torque) vs stepper (precise) vs BLDC (smooth, complex) | Phase 5 bench test |
| Load cell ADC | HX711 (current, 80 SPS) vs ADS1232 (better noise floor, 80/40 SPS) | MCU firmware revision |
| Persistence | SQLite local + Tailscale sync vs Postgres on main computer | Session recording |
