# Camera Calibration Guide

Two cameras are required for 3D skeleton reconstruction via stereo triangulation.
Calibration is a one-time setup; redo it if cameras are moved or resolution changes.

## GUI vs CLI

All steps below have an equivalent GUI in **main-desktop → Setup tab → Camera Calibration panel**. The GUI runs the same CLI internally and shows live RMS feedback in each card. Use the GUI unless you prefer the terminal.

## What you need

- Both USB cameras mounted in their final positions (don't move them after calibrating)
- A printed **ChArUco board** — instructions below
- ~10 minutes

## Step 0 — Print the ChArUco board

Generate and print the board:

```bash
cd services/pose-tracker
.venv/bin/pose-calibrate generate-board --output charuco_board.png --dpi 150
```

Open `charuco_board.png` and print it **at 100% scale** on A4 or Letter paper.  
Glue or tape it flat to a rigid backing (cardboard, clipboard). Any curl degrades accuracy.

The board is a 7×5 grid of squares, each 40 mm.  
**Measure one square with a ruler after printing** — it must be 40 mm ±1 mm. If not, adjust printer scaling and reprint.

## Step 1 — Intrinsic calibration (one camera at a time)

This measures each camera's lens distortion and focal length independently.  
Do **not** move the cameras between this step and step 2.

### Camera 0

```bash
.venv/bin/pose-calibrate intrinsic --camera 0 --output calib_cam0.json
```

A live preview window opens. Hold the board in front of the camera and:

1. Move the board to cover different areas of the frame — corners, edges, centre
2. Tilt it at various angles (±30°)
3. Press **SPACE** to capture a frame when the board is detected (green corners appear)
4. Capture at least **20 frames** spread across the frame area
5. Press **Q** to finish and calculate

Good result: `RMS < 0.5 px`  
Acceptable: `RMS < 1.5 px`  
Redo if: `RMS > 1.5 px` (blurry print, motion blur, too few frames, poor coverage)

### Camera 1

```bash
.venv/bin/pose-calibrate intrinsic --camera 1 --output calib_cam1.json
```

Same process as above.

### Auto-capture mode (optional)

If triggering manually is awkward, use `--auto-delay` to capture every N seconds automatically:

```bash
.venv/bin/pose-calibrate intrinsic --camera 0 --output calib_cam0.json --auto-delay 2.0
```

Move the board continuously — it captures every 2 seconds when the board is detected.

## Step 2 — Stereo / extrinsic calibration

This measures the **relative position and rotation** between the two cameras.  
Both cameras must see the board **simultaneously**.

```bash
.venv/bin/pose-calibrate stereo \
  --cam0 calib_cam0.json \
  --cam1 calib_cam1.json \
  --cameras 0 1 \
  --output calibration.json
```

A side-by-side window opens showing both camera feeds. Hold the board so **both cameras can see it** and:

1. Move slowly — the board must be sharp in both feeds at once
2. Cover the **overlap zone** (centre of the shared field of view)
3. Include some diagonal angles
4. Press **SPACE** to capture (frame is accepted only when both cameras detect the board)
5. Capture at least **20 frames**
6. Press **Q** to finish

Good result: Stereo `RMS < 1.0 px`  
Acceptable: `RMS < 1.5 px`

The final `calibration.json` is saved with a SHA-256 hash. Every `pose` message the tracker publishes includes this hash — if the file is changed or cameras are moved and recalibrated, the hash changes and the main app detects a mismatch.

## Step 3 — Verify

```bash
.venv/bin/pose-calibrate verify --calib calibration.json
```

Example output:

```
Calibration: calibration.json
  Hash     : OK
  Image    : 640×480 px
  Cam0 fx  : 612.4 px   FoV 54.8°   cx=318.2  cy=241.7
  Cam1 fx  : 608.9 px   FoV 55.1°   cx=322.5  cy=239.4
  Baseline : 142.3 mm   T=[142.1  -1.2  3.4]
  Stereo RMS: 0.612 px  [OK]
```

Check:
- **Hash: OK** — file is intact
- **Baseline** — should match your physical camera separation (measure with tape)
- **FoV** — should match the camera's spec (e.g. 60–90° for typical webcams)
- **cx / cy** — should be close to half the image width/height (±20 px is normal)
- **Stereo RMS < 1.5 px** — acceptable accuracy for 3 m working distance

## Step 4 — Run the pose tracker

```bash
cd services/pose-tracker
.venv/bin/pose-tracker --calib calibration.json --cameras 0 1 --backend aruco
```

Switch to YOLO when GPU is available:

```bash
.venv/bin/pose-tracker --calib calibration.json --cameras 0 1 --backend yolo
```

## Camera placement guidelines

```
         ←—— 120–200 mm ——→
    [cam0]              [cam1]
       \                  /
        \                /
         \  patient     /
          \  (2–4 m)   /
           ↓          ↓
        overlap zone ≥ 1.5 m wide at patient distance
```

| Parameter | Recommended |
|-----------|-------------|
| Baseline (cam separation) | 120–200 mm |
| Working distance | 2–4 m |
| Camera height | 1.0–1.4 m (waist–shoulder height) |
| Angle between cameras | ≤ 20° convergence |
| Both cameras | Same model, same resolution, same focal length |

Wider baseline = better depth accuracy but smaller overlap zone.  
Narrower baseline = larger overlap zone but noisier depth estimates.

## When to recalibrate

- Cameras are physically moved or rotated
- Resolution changed (e.g. 640×480 → 1280×720)
- New cameras installed
- Significant change in room temperature (thermal expansion over months)
- Pose tracker reports `calib_hash mismatch` in logs

## Single camera (temporary fallback)

If only one camera is available, run with mock cameras for the second:

```bash
.venv/bin/pose-tracker \
  --calib mock_calib.json \
  --cameras 0 mock \
  --backend aruco
```

> This produces 2D keypoints only (z=0). Orientation estimates will be less accurate.  
> `mock_calib.json` is at `services/pose-tracker/mock_calib.json`.
