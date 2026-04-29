# Envelope (all messages)

Every message — hot path MessagePack and cold path JSON — has the same envelope fields at the top level.

| Field | Type | Required | Notes |
|---|---|---|---|
| `v` | uint16 | yes | Schema major version. Subscribers reject unknown majors. |
| `ts` | int64 | yes | Microseconds since Unix epoch. Publisher local clock (host clock — MCU values are translated by mcu-bridge). |
| `src` | string | yes | Origin service id. One of: `main-desktop`, `doctor-mobile`, `display-monitor`, `vr-game`, `pose-tracker`, `mcu-bridge`, `mock-cog`, `mock-pose`. |

Per-message schemas list **only the fields beyond the envelope**.

Major versions:

- v1 — initial. All schemas in this directory are v1 unless noted.
