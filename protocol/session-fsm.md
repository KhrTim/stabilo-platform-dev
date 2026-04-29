# Session FSM

Authoritative session state lives in `main-desktop`. Every transition is broadcast on hot-path `session` topic and mirrored to cold-path `session/state`.

## States

| State | Meaning |
|---|---|
| `idle` | No session. Services may be online but doing nothing. Default after launch. |
| `setup` | Doctor selected program; main-desktop validates services + calibration. |
| `calibrate` | Camera calibration in progress (or recalibration requested). Pose tracker in calibration mode. Platform locked. |
| `ready` | All services healthy, calibration valid, awaiting `start`. CoG + pose streaming. Platform at neutral. |
| `run` | Active rehab session. Platform motion enabled. VR game running. |
| `paused` | `run` interrupted by doctor or watchdog. Platform at neutral. Streams continue. |
| `end` | Session finished cleanly. Recording flushed. Returns to `idle` after acknowledgment. |
| `fault` | Recoverable error. Platform at neutral. Operator must acknowledge to leave. |
| `estop` | Emergency stop. Platform powered down. Re-entry only via full reset to `idle`. |

## Transitions

```
idle ─────► setup ─────► calibrate ──► ready ─────► run ─────► paused ──► run
  ▲           │              │           │           │           │
  │           ▼              ▼           ▼           ▼           ▼
  └────── (cancel) ──── (cancel) ─── (cancel) ─── (end) ───── (end) ──► end
                                       │           │           │
                                       │           ▼           │
                                       │         fault ◄───────┤
                                       │           │           │
                                       └────►  estop ◄─────────┘
                                                   │
                                                   └──► (reset) ──► idle
```

## Triggers

| Event | From | Effect |
|---|---|---|
| `control/program` | doctor | `idle → setup` |
| `setup ok` | main internal | `setup → calibrate` if calibration missing/stale, else `setup → ready` |
| `control/calibrate` | doctor | `ready → calibrate` |
| `calibration ok` | pose-tracker REQ/REP | `calibrate → ready` |
| `control/session start` | doctor | `ready → run` |
| `control/session pause` | doctor | `run → paused` |
| `control/session resume` | doctor | `paused → run` |
| `control/session stop` | doctor | `run|paused → end` |
| `state.fault` from any service | hot path | `* → fault` (except `estop`) |
| `control/estop` or hot `estop` | any | `* → estop` |
| `control/session ack-end` | doctor | `end → idle` |
| `control/session reset` | doctor | `fault|estop → idle` |

## Per-state service expectations

| State | Pose tracker | MCU bridge | VR game |
|---|---|---|---|
| `idle` | preview only (no publish) | publishes neutral CoG | scene = main menu |
| `setup` | idle | neutral | main menu |
| `calibrate` | calibration mode (publishes calib status) | neutral, motors locked | calibration screen |
| `ready` | publishing pose+orientation | publishing CoG, motors at neutral | program-loaded scene, motion off |
| `run` | publishing pose+orientation | publishing CoG, executing `cmd` | scene running, publishing `cmd` |
| `paused` | publishing pose+orientation | publishing CoG, motors at neutral | scene paused, no `cmd` |
| `end` | publishing pose+orientation (recording flush) | neutral, recording flush | end screen |
| `fault` | best-effort | neutral, locked | fault screen |
| `estop` | best-effort | powered down | shutdown screen |

## Recording

`run` boundaries delimit a recording. `end` flushes to SQLite. `paused` does NOT split — pause segments are included with a flag.
