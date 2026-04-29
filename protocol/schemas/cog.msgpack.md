# `cog` — Center of gravity (hot path)

Topic: `cog`. Publisher: `mcu-bridge`. Rate: 100 Hz.

Beyond the envelope:

| Field | Type | Required | Unit | Range | Notes |
|---|---|---|---|---|---|
| `x` | float32 | yes | meters | platform-relative, X axis (left/right, +right) | 0 = platform geometric center |
| `y` | float32 | yes | meters | platform-relative, Y axis (front/back, +front) | 0 = platform geometric center |
| `z` | float32 | no | meters | optional vertical CoG estimate; null if not available |
| `weight_kg` | float32 | yes | kilograms | total downward force / 9.81 | should be > 0 during a session |
| `sensors` | array<float32, 4> | yes | newtons | per-load-cell raw force [TL, TR, BL, BR] | for diagnostics; CoG already derived |
| `tared` | bool | yes | — | — | true once `tare` command applied at session start |

MessagePack map. Field order is irrelevant; keys are short strings as listed.

Validation:
- `|x|, |y| ≤ 0.5 m` (platform half-width). Out-of-range = warn, drop frame.
- `weight_kg ∈ [0, 250]`.
