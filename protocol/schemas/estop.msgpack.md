# `estop` — Soft emergency stop (hot path)

Topic: `estop`. Publishers: anyone. Subscribers: everyone.

Beyond the envelope:

| Field | Type | Required | Notes |
|---|---|---|---|
| `reason` | string | yes | Free text shown to operator (e.g. "doctor_button", "vr_lost", "watchdog") |
| `code` | string | no | Optional `error-model.md` code |

This is best-effort. **Hardware e-stop is independent and authoritative.**
