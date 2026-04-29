# Pose3D — Multi-Camera 3D Pose Estimation

Real-time 3D human pose estimation and object tracking from multiple calibrated USB cameras.

## Platform support

| | Python app | C++ app |
|---|---|---|
| **Windows 10/11** | ✅ | ✅ (see [C++ build](#c-build-windows)) |
| **Linux (Ubuntu)** | ✅ | ✅ |

---

## Quick Start — Windows

```powershell
# One-time: allow local scripts
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser

# Install everything (Python env + optional C++ build)
.\install.ps1

# Activate environment
.venv\Scripts\Activate.ps1

# Detect connected cameras
detect-cameras

# Calibrate (example: cameras 0 and 1)
calibrate-intrinsic 0
calibrate-intrinsic 1
calibrate-extrinsic 0 1
calibrate-temporal  0 1

# Run live 3D pose estimation
live-yolo-pose-3d --cameras 0 1
```

## Quick Start — Linux

```bash
./install.sh
source .venv/bin/activate

detect-cameras
calibrate-intrinsic 0
calibrate-intrinsic 2
calibrate-extrinsic 0 2
calibrate-temporal  0 2

live-yolo-pose-3d --cameras 0 2
```

---

## Requirements

**All platforms:**
- Python 3.10 or 3.11
- 2+ USB cameras
- ChArUco calibration board — generate with `generate-charuco`
- Digital clock visible to all cameras (for `calibrate-temporal`)

**C++ build only:**
- CMake 3.15+
- Visual Studio 2022 with "Desktop development with C++" workload (Windows)
  or GCC/Clang (Linux)
- vcpkg with: `opencv zeromq cppzmq nlohmann-json gtest`
- ONNX Runtime — installed automatically via NuGet on Windows (see below);
  vendored `.so` in `vendor/onnxruntime/` on Linux

---

## Installation

### Windows

```powershell
.\install.ps1
```

The script handles:
1. **Python venv** — creates `.venv\`, installs `pose3d` with all entry points
2. **Tesseract OCR** — optional, needed for `calibrate-temporal`; installed via `winget`
3. **C++ dependencies** — optional; downloads `nuget.exe`, installs
   `Microsoft.AI.MachineLearning` (ONNX Runtime for Windows), then runs CMake
4. **YOLO model** — optional ONNX export of `yolov8n-pose.pt`

### Linux

```bash
./install.sh
source .venv/bin/activate
```

---

## Calibration Workflow

Calibration must be run in order: **intrinsic → extrinsic → temporal**.

```
# 1. Per-camera lens calibration
calibrate-intrinsic <cam_id> [--num-images 30] [--auto-delay 3]

# 2. Spatial relationship between cameras (run once with all IDs)
calibrate-extrinsic <cam1> <cam2> [<cam3>] [--num-images 30]

# 3. Shutter timing synchronization
calibrate-temporal <cam1> <cam2> [<cam3>] [--num-samples 100]

# Inspect results
visualize-calibration <cam1> <cam2> --summary
visualize-calibration <cam1> <cam2> --show-3d
```

Capture modes: press **SPACE** to capture manually, or use `--auto-delay <seconds>`.

---

## Live Pose Estimation

```powershell
# 3D pose from real cameras
live-yolo-pose-3d --cameras 0 1

# Test without cameras (uses MPI-INF-3DHP video files)
live-yolo-pose-3d-stub

# Object detection mode
live-yolo-3d --cameras 0 1

# Better model, lower resolution for speed
live-yolo-pose-3d --cameras 0 1 --model yolov8s-pose.pt --width 640 --height 480

# Coordinate system: cameras mounted 1500 mm above floor
live-yolo-pose-3d --cameras 0 1 --z-offset -1500
```

### Keyboard controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `s` | Save snapshot |
| `b` / `e` | Begin / End recording |
| `3` | Toggle 3D view |
| `a` / `d` | Rotate 3D view left / right |
| `w` / `z` | Rotate 3D view up / down |
| `r` | Reset stats |
| `p` | Toggle profiling overlay (requires `--profile`) |

---

## C++ Build (Windows)

The C++ application uses `Microsoft.AI.MachineLearning` (ONNX Runtime for Windows)
installed as a NuGet package via `nuget.exe`.

### Automated (via `install.ps1`)

`install.ps1` takes care of everything when you answer **y** to the C++ build prompt:
1. Downloads `nuget.exe` if not on PATH
2. Runs `nuget install Microsoft.AI.MachineLearning -OutputDirectory app\packages`
3. Runs CMake with the vcpkg toolchain
4. Copies runtime DLLs next to `pose3d.exe`

### Manual

```powershell
# Install NuGet CLI if needed
Invoke-WebRequest https://dist.nuget.org/win-x86-commandline/latest/nuget.exe -OutFile nuget.exe

# Install ONNX Runtime NuGet package
.\nuget.exe install Microsoft.AI.MachineLearning -OutputDirectory app\packages

# Install other dependencies (requires vcpkg)
vcpkg install opencv zeromq cppzmq nlohmann-json gtest

# Build
mkdir app\build
cd app\build
cmake .. `
  -DCMAKE_TOOLCHAIN_FILE=C:\tools\vcpkg\scripts\buildsystems\vcpkg.cmake `
  -DVCPKG_TARGET_TRIPLET=x64-windows
cmake --build . --config Release --parallel

# Run
app\build\Release\pose3d.exe --cameras 0 1
```

---

## C++ Build (Linux)

```bash
cd app
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)

./pose3d --cameras 0 2
```

The vendored ONNX Runtime `.so` in `vendor/onnxruntime/` is used automatically.

---

## Recording & Analysis

Press `b` to start recording, `e` to stop. Output is saved to
`recording_YYYYMMDD_HHMMSS/`:

| File | Contents |
|------|----------|
| `frames/frame_NNNNNN_camX.jpg` | Raw camera frames |
| `3d_views/3d_view_NNNNNN.jpg` | 3D visualisation screenshots |
| `frame_data.pkl` | Pose data — NumPy arrays, fast loading |
| `frame_data.json` | Pose data — human-readable |
| `metadata.json` | Calibration params and session info |

```
# Playback and statistics
analyze-recording recording_20231115_143022
analyze-recording recording_20231115_143022 --play --fps 30

# Export 3D trajectory to CSV
analyze-recording recording_20231115_143022 --export

# View C++-recorded data
view-3d-data recording_3d.json --play --fps 15
```

---

## All Commands

| Command | Description |
|---------|-------------|
| `detect-cameras` | Find camera IDs |
| `generate-charuco` | Print calibration board |
| `calibrate-intrinsic <id>` | Per-camera lens calibration |
| `calibrate-extrinsic <id...>` | Multi-camera spatial calibration |
| `calibrate-temporal <id...>` | Shutter timing sync |
| `visualize-calibration <id...>` | Inspect calibration quality |
| `live-yolo-pose-3d` | Live 3D skeleton estimation |
| `live-yolo-pose-3d-stub` | Same, using video files |
| `live-yolo-3d` | Live 3D object detection |
| `analyze-recording <dir>` | Replay and analyse recordings |
| `view-3d-data <file.json>` | View C++ output data |
| `export-yolo-onnx` | Export YOLO model to ONNX |
| `convert-to-json` | Convert calibration to JSON for C++ |
| `test-cameras-sync` | Debug multi-camera sync |

---

## Documentation

- **CLAUDE.md** — full developer documentation (architecture, patterns, troubleshooting)

## License

MIT
