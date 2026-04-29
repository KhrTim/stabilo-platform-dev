# `orientation` — Torso orientation (hot path)

Topic: `orientation`. Publisher: `pose-tracker`. Rate: 30 Hz.

Beyond the envelope:

| Field | Type | Required | Notes |
|---|---|---|---|
| `qw`, `qx`, `qy`, `qz` | float32 | yes | Unit quaternion. Identity = patient facing +Y, head up +Z. |
| `lean` | float32 | yes | Forward-lean angle in radians. Derived; negative = leaning back. |
| `twist` | float32 | yes | Torso twist around Z in radians. |
| `conf` | float32 | yes | 0..1 confidence (lowest of contributing keypoints). |
| `frame_id` | uint64 | yes | Same id as the `pose` frame this orientation was derived from. |
