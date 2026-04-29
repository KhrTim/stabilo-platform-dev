# Cold Path — MQTT over Tailscale

Telemetry + control between **main-desktop** (on the main computer) and **doctor-mobile** (anywhere on the tailnet). Latency-tolerant. Never used for hot control loops.

## Broker

Mosquitto runs on the main computer, bound to the Tailscale interface only. See `infra/mosquitto.conf`.

## Connection

- Endpoint: `mqtt://<main-computer-tailscale-name>:1883` for now; `mqtts://...:8883` after Phase 5 (mTLS).
- Client IDs: `<service-id>-<random-suffix>` (e.g. `doctor-mobile-3f9a`). Server enforces uniqueness.
- Keep-alive: 30 s. Last-will: publish `status/<service-id>` with `{"online": false}` on disconnect.

## Payload

JSON UTF-8. Every message has top-level `v`, `ts`, `src` (see `README.md`).

## Topic catalog

Topics use slash-delimited hierarchy. Doctor mobile MUST NOT publish to `telemetry/*` — those are read-only mirrors of hot-path data.

### Telemetry (Main → Doctor)

| Topic | Producer | Rate | QoS | Retained | Schema |
|---|---|---|---|---|---|
| `telemetry/cog` | main-desktop bridge | 10 Hz | 0 | no | `schemas/telemetry-cog.schema.json` |
| `telemetry/pose` | main-desktop bridge | 10 Hz | 0 | no | `schemas/telemetry-pose.schema.json` |
| `telemetry/orientation` | main-desktop bridge | 10 Hz | 0 | no | `schemas/telemetry-orientation.schema.json` |
| `telemetry/health` | main-desktop | 1 Hz | 0 | yes (last) | `schemas/telemetry-health.schema.json` |
| `session/state` | main-desktop | on change | 1 | yes | `schemas/session-state.schema.json` |
| `catalog/programs` | main-desktop | on change | 1 | yes | `schemas/catalog-programs.schema.json` |
| `status/<service-id>` | each service via main-desktop | on change | 1 | yes | `schemas/status.schema.json` |

### Control (Doctor → Main)

| Topic | Producer | QoS | Retained | Schema |
|---|---|---|---|---|
| `control/session` | doctor-mobile | 1 | no | `schemas/control-session.schema.json` |
| `control/program` | doctor-mobile | 1 | no | `schemas/control-program.schema.json` |
| `control/calibrate` | doctor-mobile | 1 | no | `schemas/control-calibrate.schema.json` |
| `control/estop` | doctor-mobile | 1 | no | `schemas/control-estop.schema.json` |

`control/*` messages carry a `cmd_id` (UUIDv4). Main-desktop replies on `ack/<cmd_id>` with QoS 1 within 1 s.

### Acks (Main → Doctor)

| Topic | Producer | QoS | Schema |
|---|---|---|---|
| `ack/<cmd_id>` | main-desktop | 1 | `schemas/ack.schema.json` |

## Bridge rules (hot ↔ cold)

The hot↔cold bridge in `apps/main-desktop` MUST:

1. Subscribe hot `cog`, `pose`, `orientation`, `state`, `session`.
2. Republish to MQTT at the rates in the telemetry table above (downsample by sampling, not averaging — preserves the most recent frame).
3. Strip raw timestamps from hot path; replace with bridge-issued `ts` and add `lag_ms` field showing hot-publish→bridge-publish lag (so doctor can see backend health).
4. For pose: optionally drop confidence-low keypoints to shrink payload.
5. Honor `control/*` from doctor by translating to hot-path `session`, `cmd`, or `estop` and acknowledging via `ack/<cmd_id>` once main-desktop has accepted (not when MCU has acted).
6. Republish service `status` from hot `state` heartbeats with retained MQTT messages so reconnecting doctor mobile sees current health immediately.

## Disconnect behavior

- Doctor mobile disconnect: main-desktop continues operating, queues nothing (telemetry is fire-and-forget). On reconnect, retained `session/state`, `catalog/programs`, `status/*` give doctor immediate current view.
- Main-desktop disconnect: each service's last-will publishes offline. Doctor sees session as faulted; cannot issue commands. Hot path is unaffected — services keep running.
- Broker death: services log + retry exponential backoff. No hot path impact.

## Security (planned, Phase 5)

- mTLS on broker (X.509 device certs minted by main-desktop).
- ACLs: doctor-mobile can sub `telemetry/#`, `session/#`, `catalog/#`, `status/#`, `ack/#`; pub only `control/#`. Main-desktop has full access. Other services have no MQTT credentials.
