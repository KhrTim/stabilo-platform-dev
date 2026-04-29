# `session` — FSM event broadcast (hot path)

Topic: `session`. Publisher: `main-desktop`. Subscribers: every service.

Beyond the envelope:

| Field | Type | Required | Notes |
|---|---|---|---|
| `state` | string | yes | One of `idle`, `setup`, `calibrate`, `ready`, `run`, `paused`, `end`, `fault`, `estop` |
| `prev` | string | yes | Previous state |
| `program_id` | string | no | Selected program identifier (set from `setup` onward) |
| `session_id` | string | yes | UUIDv4 of the current session lifecycle (stable from `setup` to `idle`) |
| `reason` | string | no | Why this transition (e.g. "doctor_start", "watchdog", error code) |

Services should react idempotently — they may receive `session` events on resubscribe.
