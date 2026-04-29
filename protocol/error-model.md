# Error Model

How services report problems and how the system reacts.

## Error codes

Stable string codes. Group by prefix.

| Code | Severity | Meaning | Typical source |
|---|---|---|---|
| `E.calib.missing` | fault | No calibration file | pose-tracker |
| `E.calib.stale` | fault | Calibration hash mismatch with checksum scene | pose-tracker |
| `E.calib.failed` | fault | Calibration run produced unacceptable RMS | pose-tracker |
| `E.cam.disconnect` | fault | Camera dropped | pose-tracker |
| `E.cam.sync` | warn | Frame timing mismatch beyond tolerance | pose-tracker |
| `E.pose.lowconf` | warn | Confidence below threshold for N frames | pose-tracker |
| `E.pose.gpu` | fault | GPU unavailable when GPU-required backend selected | pose-tracker |
| `E.mcu.disconnect` | fault | Serial port lost | mcu-bridge |
| `E.mcu.timeout` | fault | MCU not responding to heartbeat | mcu-bridge |
| `E.mcu.fault` | fault | MCU reported internal fault | mcu-bridge → from MCU |
| `E.mcu.estop` | estop | Hardware e-stop pressed | mcu-bridge → from MCU |
| `E.mcu.watchdog` | fault | `cmd` stream stalled in `run` | mcu-bridge → from MCU |
| `E.bus.broker_down` | warn | MQTT broker unreachable | main-desktop |
| `E.bus.zmq_proxy` | fault | ZeroMQ proxy not bound | main-desktop |
| `E.vr.headset` | warn | Headset disconnect | vr-game |
| `E.vr.framedrop` | warn | VR frame budget exceeded | vr-game |
| `E.session.invalid_transition` | warn | Bad FSM trigger; no-op | main-desktop |
| `E.cmd.bad_payload` | warn | Schema validation failed | any |

Severity levels:
- `warn` — log + report on `state`, no FSM transition.
- `fault` — `* → fault`. Operator must acknowledge.
- `estop` — `* → estop`. Hardware powered down.

## Reporting

Services report via hot-path `state` topic:

```msgpack
{
  v: 1,
  ts: <us>,
  src: "pose-tracker",
  status: "ok" | "warn" | "fault" | "estop",
  fps: 28.7,
  errors: [
    { code: "E.cam.sync", msg: "tdiff=42ms", first_ts: <us>, count: 3 }
  ]
}
```

`errors` is the current set of active issues (not a log). Once an issue resolves, drop it from the next heartbeat. Main-desktop tracks transitions: any `fault` entering the set drives the FSM transition; clearing the entry doesn't auto-recover (operator acks).

## Disconnect rules

| Service | Detection | Effect |
|---|---|---|
| pose-tracker | 3 missed `state` heartbeats (3 s) | `fault`, `E.pose.gpu`-style code based on last reason |
| mcu-bridge | 3 missed `state` heartbeats | `fault`, `E.mcu.disconnect` |
| vr-game | 3 missed `state` heartbeats | `fault` if FSM in `run`/`paused`, else warn |
| main-desktop | doctor sees no `session/state` for 5 s | doctor UI flags "main offline"; control disabled |
| broker | service can't connect | retry expo backoff; warn only; hot path unaffected |

## Reconnect

- ZMQ subscribers reconnect automatically (built-in). On reconnect, `state` heartbeats resume; main-desktop clears stale-warning.
- MQTT reconnect: clean session = false; QoS 1 control commands resume.
- MCU reconnect: bridge re-opens serial port, sends `hello`, waits for `mcu_ready` reply, then re-enters telemetry mode.

## Fault acknowledgment

Doctor sends `control/session reset` → main-desktop verifies all services back to `ok` → FSM `fault → idle`. Cannot ack while any `fault` code still in active set.
