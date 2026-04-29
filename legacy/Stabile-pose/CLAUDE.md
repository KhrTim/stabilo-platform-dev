# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## System Overview

**Platform**: Windows only (Windows 10/11).

Multi-camera calibration and 3D reconstruction toolkit for USB cameras. Two main pipelines:

1. **Calibration**: Intrinsic (per-camera) -> Extrinsic (between cameras) -> Temporal (shutter sync). Must run in this order.
2. **3D Reconstruction**: YOLO pose estimation or classical ArUco markers, matched across camera views, triangulated to 3D.

All Python commands are entry points installed via `pip install -e .` (see `pyproject.toml` for the full list). Calibration data is stored as pickle files in `calibration_data/`.

## Package Structure

```
pose3d/
├── src/pose3d/              # Core Python package
│   ├── capture_sources.py       # Camera abstraction (Real/VideoStub)
│   ├── live_yolo_pose.py        # Unified YOLO pose estimation class
│   ├── live_aruco_pose.py       # Classical CV ArUco pose estimation
│   └── reconstruction.py        # 3D reconstruction utilities
├── bin/                     # CLI entry point wrappers
├── tools/                   # Calibration scripts + utilities
├── app/                     # C++ implementation
│   ├── CMakeLists.txt
│   ├── include/             # Headers (core/, interfaces/, detectors/, publishers/, capture/, calibration/)
│   └── src/                 # Implementation (main.cpp, aruco_main.cpp, ...)
├── installer/               # Windows installer (Inno Setup)
│   ├── setup.iss                # Inno Setup script
│   ├── scripts/                 # Post-install PowerShell scripts
│   │   ├── install_packages.ps1     # winget: Python, Git, CMake, VS Build Tools
│   │   ├── setup_vcpkg.ps1         # Clone/bootstrap vcpkg, install C++ packages
│   │   ├── build_cpp.ps1           # Download OpenCV, NuGet ONNX Runtime, cmake build
│   │   └── setup_python.ps1        # Create venv, pip install, export YOLO ONNX
│   └── output/Pose3DSetup.exe   # Built installer
├── pyproject.toml           # Python package config (requires-python >=3.10,<3.12)
├── pose3d_gui.py            # Tkinter GUI control panel
└── installer_gui.ps1        # PowerShell installer GUI (alternative to Inno Setup)
```

## Windows Installer

### Building the Installer

Requires [Inno Setup 6](https://www.innosetup.com/):
```powershell
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\setup.iss
```
Output: `installer/output/Pose3DSetup.exe`

### Installer Architecture (`installer/setup.iss`)

The Inno Setup script provides a GUI wizard with:
- **Custom component page**: Checkboxes for Python, Git, CMake, VS Build Tools, vcpkg, C++ build, YOLO export
- **vcpkg config page**: Optional custom vcpkg root path
- **Post-install steps** (Pascal `[Code]` section, runs as admin):
  1. `install_packages.ps1` — installs tools via `winget`
  2. `setup_vcpkg.ps1` — clones vcpkg, installs C++ libs (zeromq, cppzmq, nlohmann-json, gtest)
  3. `build_cpp.ps1` — downloads pre-built OpenCV, NuGet ONNX Runtime, cmake configure+build
  4. `setup_python.ps1` — creates venv (via `uv` or `python -m venv`), `pip install -e .`, exports YOLO ONNX

Key design decisions in the installer:
- `[Dirs]` grants `users-modify` permission on `{app}` and `{app}\calibration_data` so calibration data can be saved without admin
- `RunPSScript()` returns Boolean to track failures; if vcpkg fails, C++ build is skipped
- Install log is written to `{app}\install.log` and displayed live in a memo widget

### Installer Scripts — Robustness Patterns

**Retry logic**: vcpkg clone (3x with exponential backoff), pip install (3x with 10s delay)

**PATH reload**: All scripts reload PATH from registry at the top so newly-installed tools (python, cmake, git) are visible:
```powershell
$m = [System.Environment]::GetEnvironmentVariable('PATH','Machine')
$u = [System.Environment]::GetEnvironmentVariable('PATH','User')
$env:PATH = "$m;$u;$env:PATH"
```

**Pre-built OpenCV** (`build_cpp.ps1`): Downloads pre-built OpenCV 4.10.0 from GitHub releases (~230MB self-extracting archive) instead of compiling from source via vcpkg (saves 30-60 min). Creates directory junctions (`vc17` -> `vc16`, `vc15` -> `vc16`) for MSVC version compatibility since the pre-built binary only ships vc16 libs.

**Python version validation** (`setup_python.ps1`): Checks `>=3.10,<3.12` before proceeding. Entry point verification confirms `detect-cameras.exe` exists after pip install.

**uv package manager**: Scripts try `uv` first (faster), fall back to pip. Output piped through `Write-Host` to suppress PowerShell `NativeCommandError` from stderr progress messages.

### Publishing Releases

```powershell
# Build installer
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\setup.iss

# Commit + push
git add installer/output/Pose3DSetup.exe
git commit -m "build(installer): rebuild installer"
git push

# Create GitLab release (requires glab CLI)
glab release create v0.2.7 installer/output/Pose3DSetup.exe --name "v0.2.7" --notes "..." --ref windows-support
```

## Developer Setup (without installer)

```powershell
pip install -e .          # Python package + all entry points
detect-cameras            # Verify cameras work
```

## C++ Build (Windows)

The installer handles this automatically. For manual builds:

**Prerequisites**: CMake 3.15+, Visual Studio Build Tools 2022, vcpkg with packages (zeromq, cppzmq, nlohmann-json, gtest), pre-built OpenCV 4.10.0, NuGet ONNX Runtime.

**Build**:
```powershell
cmake app -DCMAKE_BUILD_TYPE=Release -DOpenCV_DIR=<opencv_build_path> -DCMAKE_TOOLCHAIN_FILE=<vcpkg_root>/scripts/buildsystems/vcpkg.cmake -DVCPKG_TARGET_TRIPLET=x64-windows
cmake --build . --config Release --parallel
```

**Outputs**: `pose3d.exe` (YOLO + 3D) and `aruco_pose.exe` (ArUco + 3D). Installed to `{app}\app\build\Release\`.

**C++ prerequisites for runtime**:
1. Calibration data converted to JSON: `convert-to-json --cameras 0 2`
2. YOLO model exported to ONNX: `export-yolo-onnx`

## Key Commands

```bash
# Calibration (must run in order)
calibrate-intrinsic <cam_id> [--auto-delay 3]
calibrate-extrinsic <cam1> <cam2> [--auto-delay 4]
calibrate-temporal <cam1> <cam2> [--capture-delay 2]
visualize-calibration <cam1> <cam2> --summary

# Live 3D reconstruction
live-yolo-pose-3d --cameras 0 1             # YOLO pose
aruco-pose-3d --cameras 0 1                 # ArUco markers
live-yolo-3d --cameras 0 1                  # YOLO object detection

# Utilities
detect-cameras
generate-charuco --output board.png
export-yolo-onnx
convert-to-json --cameras 0 2
```

Live controls: `q` quit, `s` snapshot, `b`/`e` start/stop recording, `3` toggle 3D view, `a/d/w/z` rotate view.

## Architecture

### Windows-Specific Patterns

**Camera backend**: All camera scripts use `cv2.CAP_DSHOW` on Windows:
```python
if sys.platform == "win32":
    cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
```

**Qt/Wayland env vars**: Linux-only Qt env vars (`QT_QPA_PLATFORM`, `QT_QPA_PLATFORM_PLUGIN_PATH`) are guarded with `sys.platform != "win32"`.

**OpenCV ArUco headers**: `aruco_main.cpp` uses version-conditional includes since ArUco moved from `opencv2/aruco.hpp` (contrib) to `opencv2/objdetect/aruco_detector.hpp` in OpenCV 4.7+.

**MSVC M_PI**: `aruco_main.cpp` MUST have `#define _USE_MATH_DEFINES` before all includes.

### Multi-Camera Synchronization

All multi-camera scripts use the **grab/retrieve pattern** to prevent buffer accumulation:
```python
for cap in caps: cap.grab()       # Grab all cameras first (fast)
for cap in caps: cap.retrieve()   # Then retrieve (ensures temporal sync)
```
Buffer size set to 1: `cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)`

### Calibration Pipeline

- Order: Intrinsic -> Extrinsic -> Temporal (extrinsic requires intrinsic params)
- ChArUco board params MUST match across all calibration scripts
- Camera 0 = world origin for extrinsic calibration
- Files: `calibration_data/camera_{id}_intrinsic_latest.pkl`, `multicam_{ids}_extrinsic_latest.pkl`, etc.
- Stereo calibration: corners must be matched by ChArUco ID (intersection of detected IDs from both cameras)

### Pose Estimation Modes

1. **YOLO Pose** (`live_yolo_pose.py`): 17 COCO keypoints, Hungarian algorithm matching across views, confidence threshold 0.3
2. **ArUco** (`live_aruco_pose.py` / `aruco_main.cpp`): DICT_4X4_50, 4 markers (L.Shoulder, R.Shoulder, Throat, Belly), no deep learning
3. **YOLO Object Detection** (`live_yolo_3d.py`): Bounding box detection + 3D reconstruction

### 3D Visualization

Both Python and C++ use a non-interactive rendering approach:
- **Python**: matplotlib with `Agg` backend -> render to PNG buffer -> display in OpenCV window (avoids Qt conflicts)
- **C++**: Custom OpenCV perspective projection renderer (avoids VTK/MPI dependencies)

### C++ Design Notes

- ONNX Runtime: `SetIntraOpNumThreads(0)` for auto-detect (never hardcode thread count)
- ArUco target links only OpenCV + nlohmann_json (no ONNX, no ZeroMQ)
- JSON export for Python interop: `skeletons_3d.json` (single frame, press `s`), `recording_3d.json` (multi-frame, press `b`/`e`)
- View with: `view-3d-data recording_3d.json --play --fps 15`

### Dependency Injection Pattern

`CaptureSource` abstraction allows same pipeline code for real cameras and video stubs:
```python
class RealCameraSource(CaptureSource): ...   # cv2.VideoCapture
class VideoStubSource(CaptureSource): ...    # Test videos (MPI-INF-3DHP)
```

## Quality Thresholds

| Calibration | Excellent | Good | Recalibrate |
|---|---|---|---|
| Intrinsic (reprojection error) | < 0.5 px | < 1.0 px | > 1.5 px |
| Extrinsic (RMS error) | < 0.5 px | < 1.0 px | > 1.5 px |
| Temporal (std deviation) | < 1.0 ms | < 3.0 ms | > 5.0 ms |
