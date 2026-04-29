# `state` — Service heartbeat (hot path)

Topic: `state`. Publishers: every service. Rate: 1 Hz + on-change.

Beyond the envelope:

| Field | Type | Required | Notes |
|---|---|---|---|
| `status` | string | yes | One of `ok`, `warn`, `fault`, `estop` |
| `fps` | float32 | no | Loop rate of the publishing service, if applicable |
| `metrics` | map<string, float32> | no | Free-form numeric metrics (e.g. `gpu_util`, `cpu_temp`, `latency_p95_ms`) |
| `errors` | array<error> | yes | Currently-active errors (empty array if none) |

`error` map:

| Field | Type | Required | Notes |
|---|---|---|---|
| `code` | string | yes | Stable error code (see `error-model.md`) |
| `msg` | string | no | Free-text detail |
| `first_ts` | int64 | yes | When the error first appeared |
| `count` | uint32 | yes | Occurrences since first_ts |

A service publishing `errors: []` indicates "all clear". Main-desktop tracks active errors per-service and uses set diffs to drive FSM transitions.
