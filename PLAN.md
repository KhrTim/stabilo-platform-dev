# Stabilo Platform — Action Plan

## Context

Medical VR rehab system. Patient on motorized platform wears VR headset, plays game synced to platform motion targeting specific muscle groups. Doctor controls session via mobile app; sees body-mass-center (CoG) drift in real time. Two cameras feed pose-tracking app for movement validation.

Current repo state:
- `LibraAppCsharp` — Wii Balance Board WinForms prototype (.NET 4.8, ~6500 LOC). Useful only as **reference** for CoG math + sway metrics. No motorized platform code, no MCU code. To be retired.
- `Stabile-pose` — Pose tracking experiments (Python + C++). YOLO/MediaPipe/ArUco variants. Tkinter GUI tightly coupled. Reusable Python core: `reconstruction.py`, `capture_sources.py`, calibration pipeline.

User decisions (confirmed):
- Platform = **custom motorized hardware + MCU** (Wii code legacy reference)
- VR engine = **Unity**
- Build order = **Main app + data bus first**, then plug in modules
- Network = **Tailscale only** (doctor can be remote)
- GUI = Flutter (desktop main app + mobile doctor app)
- Body analysis = Python (numpy + opencv), drop C++

## Target Architecture

**Two-tier transport** (latency-driven split):

- **Hot path** — local-only, low-latency, deterministic. Pose ↔ VR ↔ Platform-MCU. Target end-to-end ≤ 20 ms. Transport: **ZeroMQ (PUB/SUB + REQ/REP) over loopback** with MessagePack payloads. No broker hop. No network.
- **Cold path** — telemetry + control to doctor mobile over Tailscale. Latency tolerated (100s of ms ok). Transport: **MQTT (Mosquitto)**. Payload: JSON.
- **Bridge**: Main app subscribes hot-path topics → republishes downsampled to MQTT for doctor mobile.

```
                       +--------------------+
                       |   Doctor Mobile    |  (Flutter, over Tailscale)
                       |  - choose program  |
                       |  - start/stop      |
                       |  - view CoG        |
                       |  - view pose       |
                       +----------+---------+
                                  | MQTT over Tailscale  (cold path)
                                  |
   +-----------------+   +--------+-----------+
   | Display Monitor |<--|     Main App       |  (Flutter Desktop)
   | (CoG + pose +   |   |  - orchestrator    |
   |  reticle)       |   |  - session FSM     |
   +-----------------+   |  - hot<->cold      |
                         |    bridge          |
                         +--+--+----+----+--+-+
                            ^  ^    ^    ^  v
                            |  |    |    |  |   ZeroMQ on loopback
                            |  |    |    |  |   (hot path)
              +-------------+  |    |    |  +-------------+
              |                |    |    |                |
    +---------+--------+   +---+----+--+ |   +------------+----+
    | Pose Tracker     |   |  MCU Bridge | |   |  Unity VR Game  |
    | (Python service) |   |  (Python)   | |   |  (OpenXR)       |
    | YOLO/MP/ArUco    |   |  Serial<-> ZMQ| |   |  ZMQ client     |
    | 2 cams + calib   |   +------+------+ |   +-----------------+
    +------------------+          |        |
                                  | UART/USB
                          +-------+--------+
                          |  Platform MCU  | (STM32 / ESP32)
                          |  load cells +  |
                          |  motor drivers |
                          |  e-stop HW pin |
                          +----------------+
```

**Hot path channels (ZeroMQ, loopback only)**:
- `tcp://127.0.0.1:5550 cog` — CoG x,y,z + weight + ts (50–100 Hz). PUB from MCU bridge.
- `tcp://127.0.0.1:5551 pose` — 3D skeleton keypoints + ts (30 Hz). PUB from pose tracker.
- `tcp://127.0.0.1:5551 orientation` — torso orientation quaternion. PUB from pose tracker.
- `tcp://127.0.0.1:5552 cmd` — motion command to platform. SUB by MCU bridge. PUB by VR game / main app.
- `tcp://127.0.0.1:5553 state` — MCU + service status. PUB by each service.
- `tcp://127.0.0.1:5554 estop` — soft e-stop signal. (Hard e-stop is wired to MCU GPIO, not software.)

**Cold path topics (MQTT, over Tailscale)**:
- `session/control` — start/stop/pause/calibrate from doctor app. Doctor → Main.
- `session/program` — game + program selection. Doctor → Main.
- `session/state` — current FSM state. Main → Doctor.
- `telemetry/cog` — downsampled CoG (10 Hz). Main → Doctor.
- `telemetry/pose` — downsampled skeleton (10–15 Hz, possibly 2D-projected). Main → Doctor.
- `telemetry/orientation` — torso orientation (10 Hz). Main → Doctor.
- `telemetry/health` — service health, FPS, disconnects. Main → Doctor.

## Salvage Strategy

**Keep** (port to new clean repos):
- `Stabile-pose/src/pose3d/reconstruction.py` — triangulation, projection, COCO skeleton utils
- `Stabile-pose/src/pose3d/capture_sources.py` — camera abstraction + dual-cam grab/retrieve sync
- `Stabile-pose/tools/` — **camera calibration pipeline** (intrinsic ChArUco → extrinsic → temporal). First-class component — entire system depends on accurate calibration.
- `Stabile-pose/src/pose3d/live_yolo_pose.py` — YOLO logic patterns (extract algorithm, ditch UI coupling)
- `Stabile-pose/bin/live_mediapipe_pose_3d.py` — MediaPipe 3D markerless starting point
- `Stabile-pose/src/pose3d/live_aruco_pose.py` — **ArUco marker-based path** (kept as marker backend)
- `LibraAppCsharp/FormMain.cs` — CoG + Covariance/sway math (lines around `infoUpdateTimer_Elapsed`) — port formulas to MCU firmware or Python

**Drop**:
- All `Stabile-pose/app/` C++ executables (~1000 LOC) + CMakeLists + vcpkg + ONNX runtime
- `Stabile-pose/pose3d_gui.py` Tkinter — replaced by Flutter desktop
- All `LibraAppCsharp` UI/Bluetooth/vJoy code — Wii not the platform anymore

**Pose tracker backends** (selectable at runtime):
- **YOLO** — markerless deep learning, 17 COCO keypoints. Default.
- **MediaPipe Pose** — markerless, 33 landmarks, lighter on CPU.
- **ArUco** — marker-based (4 fixed markers on body). Reliable in constrained rehab setups; no GPU needed.

## Repo Layout (proposed monorepo)

```
stabilo-platform-dev/
├── apps/
│   ├── main-desktop/        # Flutter desktop orchestrator
│   ├── doctor-mobile/       # Flutter mobile
│   ├── display-monitor/     # Flutter desktop CoG display (or web view)
│   └── vr-game/             # Unity project
├── services/
│   ├── pose-tracker/        # Python service (clean rewrite)
│   └── mcu-bridge/          # Python service: MQTT <-> MCU serial
├── firmware/
│   └── platform-mcu/        # STM32/ESP32 firmware
├── protocol/
│   ├── README.md            # API overview + transport-tier rules
│   ├── hot-path.md          # ZeroMQ channels, payloads, rates, ownership
│   ├── cold-path.md         # MQTT topics, payloads, ownership
│   ├── session-fsm.md       # session state machine + transitions
│   ├── error-model.md       # error codes, fault propagation, reconnect rules
│   └── schemas/             # JSON Schema (cold) + MessagePack schema (hot)
├── infra/
│   ├── mosquitto.conf
│   └── tailscale-setup.md
├── legacy/                  # archive old code; do not edit
│   ├── LibraAppCsharp/
│   └── Stabile-pose/
└── docs/
```

## Phased Plan

### Phase 0 — Foundation + API Contracts (1–2 weeks)
1. Restructure repo per layout above. Move existing dirs to `legacy/`.
2. **Author API contracts FIRST — code follows docs, not vice-versa**:
   - `protocol/hot-path.md` — every ZeroMQ channel: name, port, socket type, publisher/subscriber, message schema, rate, max latency budget, backpressure rule.
   - `protocol/cold-path.md` — every MQTT topic: same fields + retention/QoS.
   - `protocol/session-fsm.md` — full state diagram + entry/exit conditions per state.
   - `protocol/error-model.md` — error codes, who reports what, what happens on disconnect of each service.
   - `protocol/schemas/*.json` — JSON Schema for every message. Validation must be runtime-enforced.
3. Stand up Mosquitto on main computer + Tailscale on main + doctor phone.
4. Generate stub client libraries from schemas:
   - `libs/stabilo-bus-py/` — Python client (used by pose-tracker, mcu-bridge, mocks).
   - `libs/stabilo-bus-dart/` — Dart client (used by Flutter apps).
   - `libs/stabilo-bus-csharp/` — C# client (used by Unity).
   Same surface API across languages: `connect()`, `subscribe(topic, cb)`, `publish(topic, msg)`, `request(topic, msg) -> reply`. Schema validation built in.

### Phase 1 — Main App Skeleton (2–3 weeks)  ← MVP TARGET
1. **Flutter desktop main app**:
   - ZeroMQ client (hot path) + MQTT client (cold path).
   - Session FSM: `idle → calibrate → ready → run → paused → end`.
   - Hot↔cold bridge: subscribe hot path → downsample + reproject → republish to MQTT for doctor.
   - Game/program selector (stub list).
   - Live log of bus messages (debug pane).
2. **Doctor mobile (Flutter)** — over Tailscale only:
   - Choose program (subscribes catalog from main app).
   - Start / stop / pause / e-stop (soft).
   - View CoG (dial + reticle).
   - **View live patient pose** (skeleton render from `telemetry/pose`).
   - View health/status indicators per service.
3. **Display monitor**: Flutter window showing CoG dot vs center reticle + live skeleton + program info. Subscribe hot path directly (same machine).
4. **Mock publishers** (Python scripts) for `cog`, `pose`, `orientation`, `state` — so all UI works before real hardware/cameras.
5. **Latency harness**: timestamp every message at publish; main app records p50/p95/p99 per channel and logs to `telemetry/health`. Used as regression detector through later phases.

### Phase 2 — Camera Calibration + Pose Tracker Service (2–3 weeks)
1. **Camera calibration is the precondition. Build it first.**
   - `services/pose-tracker/calibration/` CLI workflow:
     a. Intrinsic per camera (ChArUco board, ≥30 frames, RMS reprojection error logged).
     b. Extrinsic stereo pair (shared ChArUco board view).
     c. Temporal sync between cameras (clock OCR or strobe).
   - Output: `calibration.json` versioned + signed (hash). Pose tracker refuses to start with invalid/missing calibration.
   - Recalibration command exposed as `session/control` action so doctor can trigger it.
2. New Python package `services/pose-tracker/`. Reuse `reconstruction.py` + `capture_sources.py`.
3. Headless service: 2 cams in → triangulated 3D skeleton → ZeroMQ hot-path PUB.
4. **Pluggable backend** (selectable at runtime via config or `session/control`):
   - YOLO (ultralytics, default — strong full-body keypoints, GPU).
   - MediaPipe Pose (Tasks API, 33 landmarks, lighter on CPU).
   - ArUco (marker-based, 4 body markers, deterministic — fallback when DL backends fail or for high-reliability sessions).
5. Compute torso orientation (quaternion from shoulders + hips) → publish on hot path.
6. GPU acceleration mandatory (CUDA on NVIDIA / Metal on Apple) — fall-back to CPU only with explicit flag and warning.
7. Service publishes `state` with FPS, dropped frames, calibration hash, backend in use.

### Phase 3 — MCU Firmware + Bridge (3–4 weeks)
1. Firmware on chosen MCU (STM32 / ESP32 — pick based on motor driver needs):
   - Read load cells (4× HX711 / ADS1232) → CoG math (port from LibraAppCsharp Covariance/CoG).
   - Drive motors (servo/stepper/BLDC).
   - **Serial protocol**: COBS-framed MessagePack over USB CDC. Documented in `protocol/mcu-serial.md`.
   - Hardware e-stop: physical button pulls GPIO line that cuts motor PWM **in firmware**, independent of any software bus.
2. `services/mcu-bridge/` Python: serial ↔ ZeroMQ hot-path translator.
   - Subscribes `cmd` → forwards to MCU.
   - Reads MCU telemetry → publishes `cog` + `state`.
   - Sub-millisecond translation overhead.
3. Safety:
   - Software watchdog: if `cmd` stream stops > 250 ms during run, MCU returns to neutral.
   - Soft e-stop on hot-path topic `estop` cascades to neutral.
   - Hard e-stop is hardware (above).

### Phase 4 — Unity VR Game (4+ weeks)
1. Unity project with OpenXR. One reference game (e.g., balance-target reach).
2. **NetMQ** (ZeroMQ for .NET) client — hot path only. Runs on same machine as broker-less ZeroMQ pubs/subs.
3. Game subscribes `pose/orientation`, `cog`, `session/control`. Publishes `cmd` (motion sync targets) and `game/state`.
4. Frame-time budget: VR loop 90 Hz. Bus reads must be non-blocking (poll with zero timeout).
5. Optional fallback: shared memory file for skeleton if ZMQ adds measurable jitter.

### Phase 5 — Integration + Hardening
1. **Latency budgets enforced** (verify with Phase 1 latency harness):
   - Hot path CoG → VR motion cmd: **≤ 20 ms p95**
   - Hot path pose → VR: **≤ 30 ms p95**
   - VR cmd → MCU motor PWM: **≤ 15 ms p95**
   - Cold path main → doctor mobile: ≤ 500 ms p95 (acceptable; network-bound).
2. Session recording (SQLite locally; option to sync via Tailscale).
3. Reconnect logic, broker death handling, MCU disconnect handling, camera disconnect handling — each an explicit FSM transition documented in `protocol/error-model.md`.
4. Cold-path security: mTLS on MQTT over Tailscale. Hot path stays on loopback only — no auth needed.

## Critical Files to Create / Modify

| Path | Purpose |
|---|---|
| `protocol/README.md` | API overview + transport-tier rules |
| `protocol/hot-path.md` | ZeroMQ channel contracts (loopback) |
| `protocol/cold-path.md` | MQTT topic contracts (Tailscale) |
| `protocol/session-fsm.md` | Session state machine |
| `protocol/error-model.md` | Error codes + reconnect rules |
| `protocol/mcu-serial.md` | MCU USB CDC framing + payloads |
| `protocol/schemas/*.json` | JSON Schema per cold-path topic |
| `protocol/schemas/*.msgpack.md` | MessagePack schemas per hot-path channel |
| `libs/stabilo-bus-py/` | Python bus client lib |
| `libs/stabilo-bus-dart/` | Dart bus client lib |
| `libs/stabilo-bus-csharp/` | C# (Unity) bus client lib |
| `infra/mosquitto.conf` | Broker config (cold path only) |
| `apps/main-desktop/lib/services/hot_bus.dart` | ZeroMQ hot-path client |
| `apps/main-desktop/lib/services/cold_bus.dart` | MQTT cold-path client |
| `apps/main-desktop/lib/services/bridge.dart` | Hot↔cold downsampler |
| `apps/main-desktop/lib/state/session_state.dart` | Session FSM |
| `apps/doctor-mobile/lib/views/pose_viewer.dart` | Live skeleton render |
| `services/pose-tracker/pose_tracker/main.py` | Headless service entry |
| `services/pose-tracker/pose_tracker/calibration/` | Calibration CLI + checks |
| `services/pose-tracker/pose_tracker/backends/yolo.py` | YOLO backend (markerless) |
| `services/pose-tracker/pose_tracker/backends/mediapipe.py` | MediaPipe backend (markerless) |
| `services/pose-tracker/pose_tracker/backends/aruco.py` | ArUco backend (markers) |
| `services/pose-tracker/pose_tracker/reconstruction.py` | (port from legacy) |
| `services/pose-tracker/pose_tracker/capture_sources.py` | (port from legacy) |
| `services/mcu-bridge/mcu_bridge/main.py` | Serial ↔ ZeroMQ |
| `firmware/platform-mcu/src/main.c` | MCU entry |
| `firmware/platform-mcu/src/cog.c` | CoG math (port from LibraAppCsharp) |
| `firmware/platform-mcu/src/estop.c` | Hardware e-stop ISR |

## Open Decisions to Park (decide before phase that needs them)

- **MCU model**: STM32F4 vs ESP32-S3. Drives motor driver choice.
- **Motor type**: servo vs stepper vs BLDC.
- **Load cell ADC**: HX711 vs ADS1232 (latter has better noise floor).
- **Persistence**: SQLite local + Tailscale sync vs Postgres on main computer.
- **TLS on MQTT**: rely on Tailscale WireGuard or add mTLS too.

## Verification

Per phase:
- **Phase 0**: `mosquitto_pub` / `mosquitto_sub` round-trip from doctor mobile (over Tailscale) to main computer.
- **Phase 1**: Mock CoG publisher → display monitor reticle moves; doctor mobile start button toggles session FSM in main app.
- **Phase 2**: Stand in front of 2 cams → MQTT `pose/skeleton` shows live keypoints; sub from main app, render skeleton.
- **Phase 3**: MCU on bench, lean on platform → real `platform/cog` matches Wii reference within tolerance; cmd to move 5 cm executes.
- **Phase 4**: Wear VR + stand on platform → game scene reacts to torso orientation; platform sways with game.
- **Phase 5**: Full session recorded end-to-end. Replay possible from log.

## API Documentation Standards (mandatory)

Every channel/topic doc entry must include:
1. **Name + transport tier** (hot ZMQ / cold MQTT / serial).
2. **Direction + ownership** — who is sole publisher, who may subscribe.
3. **Payload schema** with field types, units, ranges, required/optional flags.
4. **Rate** (Hz) + max payload size.
5. **Latency budget** (p95 target).
6. **Backpressure rule** — drop oldest / drop newest / block.
7. **Lifecycle** — when produced (FSM states), when paused.
8. **Error/timeout behavior** — what subscribers do on stale data.
9. **Versioning** — schema version field on every message; clients reject unknown major versions.

Generated docs (markdown + diagrams) live in `protocol/`. Schemas live in `protocol/schemas/`. Client libs in `libs/` are generated from schemas where possible — never hand-maintain types in two places.

## Risks

1. **Hot-path jitter** — Python GIL + GC can spike. Mitigation: pose tracker runs in dedicated process with priority; ZMQ uses bounded queues with drop-oldest; latency harness alarms on p99 breach.
2. **Markerless accuracy in occluded poses** — patient may turn or be partly out of frame, YOLO/MediaPipe degrade. Mitigation: dual-camera triangulation + backend hot-swap on confidence drop; ArUco marker backend available for high-reliability sessions.
3. **Calibration drift** — bumps to cameras invalidate extrinsics. Mitigation: calibration hash in every pose message; checksum over fixed scene markers as periodic self-check.
4. **Pose tracker GPU saturation** — Mitigation: GPU mandatory; benchmark per backend documented.
5. **Safety** — moving platform with patient on it. Hard e-stop wired to MCU GPIO, never over software bus. Confirm before Phase 3 begins.
6. **Tailscale partial outage** — doctor mobile loses link mid-session. Hot path is unaffected; main app continues, queues telemetry, doctor reconnect resumes.
