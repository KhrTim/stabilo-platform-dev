# Hot Path — ZeroMQ on loopback

All hot-path services run on the **main computer**. Transport is ZeroMQ bound to `127.0.0.1`. **No remote access permitted.** Wire format is MessagePack.

## Why ZeroMQ + loopback

- No broker hop → sub-millisecond fan-out.
- Bounded queues + drop-oldest semantics fit telemetry-style data.
- Battle-tested clients in Python (pyzmq), C# (NetMQ), Dart (dartzmq / FFI fallback).
- Loopback is private to the host → no auth, no TLS, no network jitter.

## Socket model

We use **two independent XPUB/XSUB proxies** hosted by the main app, one per direction class:

- `tcp://127.0.0.1:5550` — **telemetry** XSUB (services publish here)
- `tcp://127.0.0.1:5551` — **telemetry** XPUB (subscribers connect here)
- `tcp://127.0.0.1:5560` — **commands** XSUB (controllers publish here)
- `tcp://127.0.0.1:5561` — **commands** XPUB (actuators subscribe here)

Why a proxy: lets services come and go without point-to-point reconnect storms; gives main app a tap point to mirror to cold path; keeps multi-publisher scenarios (e.g. backup mock) clean.

REQ/REP (request/reply) channels bind directly to a fixed port — listed per channel below.

## Frame format

Every hot-path message is a **two-frame ZMQ message**:

1. Topic frame — UTF-8 bytes, no trailing null. Used for ZMQ prefix-match subscriptions.
2. Payload frame — MessagePack-encoded map. Top-level keys always include `v`, `ts`, `src` (see `README.md`).

## Channel catalog

### `cog` — Center-of-gravity from MCU bridge

| Field | Value |
|---|---|
| Topic | `cog` |
| Direction | telemetry (port 5550 in / 5551 out) |
| Publisher | `mcu-bridge` (one) |
| Subscribers | `main-desktop`, `vr-game`, `display-monitor` |
| Rate | 100 Hz nominal, 50 Hz minimum |
| Max payload | 128 B |
| Latency budget | publish → VR sub: ≤ 5 ms p95 |
| Backpressure | drop-oldest, queue depth 4 |
| Lifecycle | active in FSM `ready`, `run`, `paused` |
| Schema | `schemas/cog.msgpack.md` |
| Stale handling | subscriber treats data > 100 ms old as stale; reports on `state` |

### `pose` — 3D skeleton from pose tracker

| Field | Value |
|---|---|
| Topic | `pose` |
| Direction | telemetry |
| Publisher | `pose-tracker` (one) |
| Subscribers | `main-desktop`, `vr-game`, `display-monitor` |
| Rate | 30 Hz nominal |
| Max payload | 4 KB |
| Latency budget | publish → VR sub: ≤ 15 ms p95 |
| Backpressure | drop-oldest, queue depth 2 |
| Lifecycle | active in FSM `calibrate` (preview), `ready`, `run`, `paused` |
| Schema | `schemas/pose.msgpack.md` |

### `orientation` — Torso orientation quaternion

| Field | Value |
|---|---|
| Topic | `orientation` |
| Direction | telemetry |
| Publisher | `pose-tracker` |
| Subscribers | `main-desktop`, `vr-game` |
| Rate | 30 Hz |
| Max payload | 96 B |
| Latency budget | ≤ 15 ms p95 |
| Backpressure | drop-oldest, queue depth 2 |
| Schema | `schemas/orientation.msgpack.md` |

### `state` — Service health

| Field | Value |
|---|---|
| Topic | `state` |
| Direction | telemetry |
| Publishers | every service (one frame per service per second) |
| Subscribers | `main-desktop` |
| Rate | 1 Hz heartbeat + on-change |
| Max payload | 1 KB |
| Schema | `schemas/state.msgpack.md` |
| Stale handling | main app declares service dead after 3 missed heartbeats; transitions FSM to `fault` |

### `cmd` — Motion command to platform

| Field | Value |
|---|---|
| Topic | `cmd` |
| Direction | command (port 5560 in / 5561 out) |
| Publishers | `vr-game` (primary), `main-desktop` (override) |
| Subscriber | `mcu-bridge` |
| Rate | 100 Hz nominal during `run` |
| Max payload | 128 B |
| Latency budget | publisher → motor PWM: ≤ 15 ms p95 |
| Backpressure | drop-oldest, queue depth 1 (only most recent matters) |
| Lifecycle | only honored in FSM `run` |
| Watchdog | if no `cmd` for > 250 ms during `run`, MCU returns to neutral and emits `state.fault` |
| Schema | `schemas/cmd.msgpack.md` |

### `estop` — Soft emergency stop

| Field | Value |
|---|---|
| Topic | `estop` |
| Direction | command |
| Publishers | `main-desktop`, `doctor-mobile` (via main app), any service detecting fault |
| Subscribers | every service |
| Rate | event-only |
| Schema | `schemas/estop.msgpack.md` |

**Hard e-stop is hardware** — physical button wired to MCU GPIO that cuts motor PWM in firmware, independent of any software bus. The soft `estop` topic is best-effort; never relied on for safety.

### `session` — FSM events broadcast

| Field | Value |
|---|---|
| Topic | `session` |
| Direction | telemetry |
| Publisher | `main-desktop` |
| Subscribers | every service |
| Rate | event-only |
| Schema | `schemas/session.msgpack.md` |
| Use | services start/stop their work based on FSM state transitions |

## REQ/REP channels

For request/reply (e.g. ask pose-tracker to recalibrate, fetch current calibration hash, swap backend):

| Endpoint | Server | Port | Schema |
|---|---|---|---|
| `pose.control` | `pose-tracker` | `tcp://127.0.0.1:5570` | `schemas/pose-control.msgpack.md` |
| `mcu.control` | `mcu-bridge` | `tcp://127.0.0.1:5571` | `schemas/mcu-control.msgpack.md` |

Timeout: 500 ms. Three retries. After that, caller marks server unhealthy and emits `state.fault`.

## Discovery

Services know endpoints via env vars:

```
STABILO_HOT_TELEMETRY_IN=tcp://127.0.0.1:5550
STABILO_HOT_TELEMETRY_OUT=tcp://127.0.0.1:5551
STABILO_HOT_CMD_IN=tcp://127.0.0.1:5560
STABILO_HOT_CMD_OUT=tcp://127.0.0.1:5561
STABILO_HOT_POSE_CTRL=tcp://127.0.0.1:5570
STABILO_HOT_MCU_CTRL=tcp://127.0.0.1:5571
```

Defaults match the table above. `libs/stabilo-bus-*` reads these env vars on `connect()`.
