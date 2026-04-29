# `cmd` — Motion command (hot path)

Topic: `cmd`. Publishers: `vr-game` (primary), `main-desktop` (override). Subscriber: `mcu-bridge`. Rate: 100 Hz.

Beyond the envelope:

| Field | Type | Required | Unit | Range | Notes |
|---|---|---|---|---|---|
| `mode` | string | yes | — | `target` \| `hold` \| `neutral` | what the actuator should do |
| `target_x` | float32 | mode=`target` | meters | [-0.1, 0.1] | desired tilt translation X |
| `target_y` | float32 | mode=`target` | meters | [-0.1, 0.1] | desired tilt translation Y |
| `target_pitch` | float32 | mode=`target` | radians | [-0.2, 0.2] | desired pitch angle |
| `target_roll` | float32 | mode=`target` | radians | [-0.2, 0.2] | desired roll angle |
| `speed` | float32 | mode=`target` | 0..1 | rate scale; 1.0 = max safe |
| `seq` | uint32 | yes | — | monotonic per-publisher counter; mcu-bridge drops out-of-order |

`mode` semantics:
- `target` — go to specified pose at given speed; held until next command.
- `hold` — freeze current pose.
- `neutral` — return to neutral; ignore other fields.

MCU clamps targets to its configured limits (set via `set_limits` over MCU serial); out-of-range request emits `state.warn E.cmd.bad_payload` but is still clamped+executed.
