# `pose` — 3D skeleton (hot path)

Topic: `pose`. Publisher: `pose-tracker`. Rate: 30 Hz.

Beyond the envelope:

| Field | Type | Required | Notes |
|---|---|---|---|
| `backend` | string | yes | One of `yolo`, `mediapipe`, `aruco` |
| `calib_hash` | string | yes | First 8 hex chars of calibration file SHA-256 |
| `kps` | array<keypoint> | yes | Keypoint list, length depends on backend |
| `frame_id` | uint64 | yes | Monotonic per-publisher frame counter |
| `cam_ts` | array<int64, 2> | yes | Capture-time microseconds for cam0, cam1 |

`keypoint` (MessagePack array of 5 elements, fixed order):

```
[ id: uint8, x: float32, y: float32, z: float32, conf: float32 ]
```

- `id` — backend-specific landmark id. See backend conventions:
  - YOLO: 17 COCO keypoints (`schemas/_keypoints-yolo.md`)
  - MediaPipe: 33 landmarks (`schemas/_keypoints-mediapipe.md`)
  - ArUco: 4 fixed markers (`schemas/_keypoints-aruco.md`)
- `x,y,z` — meters, world frame defined by extrinsic calibration. Origin = platform center.
- `conf` — 0..1; backends without per-keypoint confidence emit 1.0.

Validation:
- `kps` length must match backend's expected count.
- `|x|, |y| ≤ 2.5 m`, `0 ≤ z ≤ 2.5 m`. Out-of-range keypoints set `conf=0`; not dropped.
