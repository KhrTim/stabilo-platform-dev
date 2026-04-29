# Stabilo Bus Protocol

Source of truth for all inter-service communication. Code follows these docs — never the other way around. Generated client libraries (`libs/stabilo-bus-*`) are derived from `schemas/`.

## Two-tier transport

| Tier | Transport | Use | Latency budget (p95) | Auth |
|---|---|---|---|---|
| Hot | ZeroMQ on `127.0.0.1` loopback, MessagePack | Pose ↔ VR ↔ MCU on main computer | ≤ 30 ms end-to-end | none (loopback) |
| Cold | MQTT over Tailscale, JSON | Main app ↔ Doctor mobile telemetry + control | ≤ 500 ms | mTLS (planned phase 5) |

**Rule**: control loops that affect physical platform motion or VR rendering MUST go on the hot path. Operator UI only goes on the cold path.

## Documents

- `hot-path.md` — every ZeroMQ channel: address, socket type, publisher, subscribers, payload schema, rate, latency budget, backpressure.
- `cold-path.md` — every MQTT topic: same fields + QoS + retention.
- `mcu-serial.md` — MCU ↔ MCU bridge USB CDC framing + payloads.
- `session-fsm.md` — full session state machine.
- `error-model.md` — error codes, fault propagation, reconnect rules.
- `schemas/` — JSON Schema for cold-path topics (`*.schema.json`) + MessagePack schema docs for hot-path channels (`*.msgpack.md`). Every message type has a schema.

## Versioning

Every message has top-level fields:

| Field | Type | Required | Notes |
|---|---|---|---|
| `v` | uint16 | yes | Schema major version. Subscribers reject unknown majors. |
| `ts` | int64 | yes | Unix epoch microseconds. Publisher local clock. |
| `src` | string | yes | Origin service id (e.g. `pose-tracker`, `mcu-bridge`, `vr-game`, `main-desktop`, `doctor-mobile`). |

Minor schema changes (additive optional fields) keep the same major. Breaking changes bump major and ship alongside an updated `libs/stabilo-bus-*`.

## Service IDs (canonical)

`main-desktop`, `doctor-mobile`, `display-monitor`, `vr-game`, `pose-tracker`, `mcu-bridge`, `mock-cog`, `mock-pose`.

## Time

All timestamps are microseconds since Unix epoch (`int64`). Hot-path consumers can compare timestamps directly because all hot-path services run on the same machine. Cold-path consumers (doctor mobile) must NOT use absolute timestamps for latency math — use the bridge's relative timing.
