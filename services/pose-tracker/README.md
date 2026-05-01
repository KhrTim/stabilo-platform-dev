# pose-tracker

Python service — stereo 3D human pose estimation at ~60 fps.

## Role

- Opens two USB cameras (or mock backends).
- Detects 17 COCO keypoints per frame using ArUco markers or YOLO.
- Triangulates 2D detections into 3D points using stereo calibration.
- Publishes `pose` (3D keypoints) and `orientation` (trunk angle) topics on ZMQ bus.
- Embeds calibration file SHA-256 hash in every `pose` message — main-desktop detects hash mismatches.

## Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Run

**Mock cameras (no hardware):**
```bash
.venv/bin/pose-tracker \
  --calib mock_calib.json \
  --cameras mock \
  --backend mock
```

**Real cameras (after calibration):**
```bash
.venv/bin/pose-tracker \
  --calib calibration.json \
  --cameras 0 1 \
  --backend aruco      # or --backend yolo (requires GPU)
```

## Camera calibration

Use the GUI: **main-desktop → Setup → Camera Calibration**, or CLI:

```bash
.venv/bin/pose-calibrate intrinsic --camera 0 --output calib_cam0.json
.venv/bin/pose-calibrate intrinsic --camera 1 --output calib_cam1.json
.venv/bin/pose-calibrate stereo --cam0 calib_cam0.json --cam1 calib_cam1.json --output calibration.json
.venv/bin/pose-calibrate verify --calib calibration.json
```

See `docs/camera-calibration.md` for quality thresholds (intrinsic RMS < 0.5 px ideal, stereo RMS < 1.0 px ideal).

## Test

```bash
.venv/bin/pytest -q   # 31 tests
```

## ZMQ output

| Topic | Rate | Payload keys |
|---|---|---|
| `pose` | ~60 Hz | `keypoints` (17×3), `calib_hash`, `ts` |
| `orientation` | ~60 Hz | `trunk_angle_deg`, `ts` |
