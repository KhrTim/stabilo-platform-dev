# install.ps1 - Windows installation script for Multi-Camera 3D Pose Estimation
#
# Usage (run from repository root in PowerShell):
#   Set-ExecutionPolicy RemoteSigned -Scope CurrentUser   # one-time, if needed
#   .\install.ps1

#Requires -Version 5.1
$ErrorActionPreference = "Stop"

# $PSScriptRoot is the directory containing this script (reliable in PS 3+).
$ScriptDir = $PSScriptRoot
Set-Location $ScriptDir

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host " Installing Multi-Camera 3D Pose Estimation"
Write-Host "========================================="
Write-Host ""

function success($msg) { Write-Host "  [OK] $msg" -ForegroundColor Green }
function warn($msg)    { Write-Host "  [!]  $msg" -ForegroundColor Yellow }
function fail($msg)    {
    Write-Host "  [ERR] $msg" -ForegroundColor Red
    exit 1
}

# Helper: reload PATH from both Machine and User registry keys into the current session.
function Reload-Path {
    $machinePath = [System.Environment]::GetEnvironmentVariable("PATH", "Machine")
    $userPath    = [System.Environment]::GetEnvironmentVariable("PATH", "User")
    # Prepend freshly-read paths so newly-installed tools are found.
    $env:PATH = "$machinePath;$userPath;$env:PATH"
}

# -------------------------------------------------------
# Step 1: Python environment
# -------------------------------------------------------
Write-Host "-----------------------------------------"
Write-Host " Step 1: Python Environment"
Write-Host "-----------------------------------------"

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    $pythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
}
if (-not $pythonCmd) {
    fail "Python not found. Install Python 3.10-3.11 from https://www.python.org/downloads/ (tick 'Add to PATH')."
}
# Capture version; Python prints to stdout, so 2>&1 is not needed but harmless.
$pyver = & $pythonCmd.Source --version 2>&1
success "Found $pyver"

# ---------- uv ----------
$uvCmd = Get-Command uv -ErrorAction SilentlyContinue
$useUv = $false

if ($uvCmd) {
    success "uv already installed: $($uvCmd.Source)"
    $useUv = $true
} else {
    Write-Host "  Installing uv package manager..."
    $uvInstallScript = Join-Path $env:TEMP "uv-install.ps1"
    try {
        Invoke-WebRequest -Uri "https://astral.sh/uv/install.ps1" -OutFile $uvInstallScript -UseBasicParsing
    } catch {
        fail "Failed to download uv installer: $_"
    }
    # Run installer in a sub-shell so it can set its own variables.
    & powershell.exe -ExecutionPolicy Bypass -File $uvInstallScript

    # The uv installer puts the binary at %USERPROFILE%\.local\bin on Windows.
    $uvDefaultBin = Join-Path $env:USERPROFILE ".local\bin"
    if (Test-Path (Join-Path $uvDefaultBin "uv.exe")) {
        # Prepend the known bin dir rather than doing a full PATH reload,
        # which could reorder PATH in unexpected ways mid-session.
        $env:PATH = "$uvDefaultBin;$env:PATH"
    } else {
        # Fall back to a full registry reload in case installer used a different location.
        Reload-Path
    }

    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCmd) {
        success "uv installed: $($uvCmd.Source)"
        $useUv = $true
    } else {
        warn "uv not found in PATH after installation; falling back to pip."
    }
}

# ---------- Virtual environment ----------
if (-not (Test-Path (Join-Path $ScriptDir ".venv"))) {
    Write-Host "  Creating virtual environment..."
    if ($useUv) {
        & uv venv (Join-Path $ScriptDir ".venv")
    } else {
        & $pythonCmd.Source -m venv (Join-Path $ScriptDir ".venv")
    }
    if ($LASTEXITCODE -ne 0) { fail "Failed to create virtual environment." }
}
success "Virtual environment ready"

# ---------- Install Python package ----------
Write-Host "  Installing pose3d package (editable mode)..."
if ($useUv) {
    & uv pip install -e $ScriptDir
} else {
    $pipExe = Join-Path $ScriptDir ".venv\Scripts\pip.exe"
    & $pipExe install -e $ScriptDir
}
if ($LASTEXITCODE -ne 0) { fail "pip install failed." }
success "pose3d package installed with entry points"

# -------------------------------------------------------
# Step 2: Tesseract OCR  (needed by calibrate-temporal)
# -------------------------------------------------------
Write-Host ""
Write-Host "-----------------------------------------"
Write-Host " Step 2: Tesseract OCR (temporal calibration)"
Write-Host "-----------------------------------------"

if (Get-Command tesseract -ErrorAction SilentlyContinue) {
    success "Tesseract already installed"
} else {
    warn "Tesseract not found. The 'calibrate-temporal' command requires it."
    $installTess = Read-Host "  Install Tesseract via winget now? [y/N]"
    if ($installTess -match "^[Yy]$") {
        # Check winget availability first.
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            warn "winget not found. Install App Installer from the Microsoft Store, then re-run."
            warn "Manual download: https://github.com/UB-Mannheim/tesseract/wiki"
        } else {
            winget install --id UB-Mannheim.TesseractOCR --exact --silent
            if ($LASTEXITCODE -ne 0) {
                warn "winget install may have failed (exit code $LASTEXITCODE). Check manually."
            } else {
                Reload-Path
                if (Get-Command tesseract -ErrorAction SilentlyContinue) {
                    success "Tesseract installed"
                } else {
                    warn "Tesseract installed but not yet in PATH. Open a new terminal after setup."
                }
            }
        }
    } else {
        warn "Skipped. Install later: winget install UB-Mannheim.TesseractOCR"
        warn "After installing, add Tesseract to PATH. Set TESSDATA_PREFIX if OCR fails."
    }
}

# -------------------------------------------------------
# Step 3: C++ Application (optional)
# -------------------------------------------------------
Write-Host ""
Write-Host "-----------------------------------------"
Write-Host " Step 3: C++ Application (optional)"
Write-Host "-----------------------------------------"
Write-Host "  Prerequisites:"
Write-Host "    CMake 3.15+  :  winget install Kitware.CMake"
Write-Host "    VS 2022      :  winget install Microsoft.VisualStudio.2022.BuildTools"
Write-Host "                    (select 'Desktop development with C++' workload)"
Write-Host "    vcpkg        :  https://github.com/microsoft/vcpkg"
Write-Host "                    vcpkg install opencv zeromq cppzmq nlohmann-json gtest"
Write-Host ""

$buildCpp = Read-Host "  Set up and build the C++ application? [y/N]"
if ($buildCpp -notmatch "^[Yy]$") {
    warn "Skipping C++ build (Python-only installation)"
} else {

    # ---- nuget.exe ----
    # The NuGet CLI (nuget.exe) is a standalone executable used to install native
    # C++ NuGet packages.  'dotnet add package' is .NET SDK-only and does not work
    # for CMake projects.  We download nuget.exe directly from the official CDN if
    # it is not already on PATH.
    $nugetExePath = $null
    $nugetOnPath  = Get-Command nuget -ErrorAction SilentlyContinue
    if ($nugetOnPath) {
        $nugetExePath = $nugetOnPath.Source
        success "nuget.exe found: $nugetExePath"
    } else {
        $nugetLocalPath = Join-Path $env:USERPROFILE ".nuget\nuget.exe"
        if (Test-Path $nugetLocalPath) {
            $nugetExePath = $nugetLocalPath
            success "nuget.exe found at $nugetExePath"
        } else {
            Write-Host "  Downloading nuget.exe from nuget.org CDN..."
            $nugetLocalDir = Split-Path $nugetLocalPath
            if (-not (Test-Path $nugetLocalDir)) {
                New-Item -ItemType Directory -Path $nugetLocalDir | Out-Null
            }
            try {
                Invoke-WebRequest `
                    -Uri "https://dist.nuget.org/win-x86-commandline/latest/nuget.exe" `
                    -OutFile $nugetLocalPath `
                    -UseBasicParsing
                success "nuget.exe downloaded to $nugetLocalPath"
                $nugetExePath = $nugetLocalPath
            } catch {
                fail "Failed to download nuget.exe: $_`nCheck your internet connection."
            }
        }
    }

    # ---- Microsoft.AI.MachineLearning NuGet package ----
    # This package ships native C++ headers, an import library (.lib), and the
    # runtime DLL.  CMakeLists.txt discovers it by globbing app/packages/.
    $packagesDir = Join-Path $ScriptDir "app\packages"

    $existingPkg = $null
    if (Test-Path $packagesDir) {
        $existingPkg = Get-ChildItem -Path $packagesDir -Directory `
                           -Filter "Microsoft.AI.MachineLearning.*" `
                           -ErrorAction SilentlyContinue |
                       Sort-Object Name |
                       Select-Object -Last 1
    }

    if ($existingPkg) {
        success "Microsoft.AI.MachineLearning already present: $($existingPkg.Name)"
    } else {
        Write-Host "  Installing Microsoft.AI.MachineLearning via NuGet..."
        if (-not (Test-Path $packagesDir)) {
            New-Item -ItemType Directory -Path $packagesDir | Out-Null
        }
        & $nugetExePath install Microsoft.AI.MachineLearning `
            -OutputDirectory $packagesDir `
            -NonInteractive
        if ($LASTEXITCODE -ne 0) {
            fail "nuget install Microsoft.AI.MachineLearning failed (exit $LASTEXITCODE).`nCheck your internet connection."
        }
        # Verify the package actually appeared.
        $existingPkg = Get-ChildItem -Path $packagesDir -Directory `
                           -Filter "Microsoft.AI.MachineLearning.*" `
                           -ErrorAction SilentlyContinue |
                       Sort-Object Name |
                       Select-Object -Last 1
        if (-not $existingPkg) {
            fail "Package directory not found after nuget install. Check $packagesDir."
        }
        success "Microsoft.AI.MachineLearning installed: $($existingPkg.Name)"
    }

    # ---- CMake configure + build ----
    $cmakeCmd = Get-Command cmake -ErrorAction SilentlyContinue
    if (-not $cmakeCmd) {
        warn "cmake not found on PATH."
        warn "Install: winget install Kitware.CMake  (then open a new terminal)"
        warn "Once installed, build manually:"
        warn "  cd app\build"
        warn "  cmake .. -DCMAKE_TOOLCHAIN_FILE=<vcpkg>\scripts\buildsystems\vcpkg.cmake -DVCPKG_TARGET_TRIPLET=x64-windows"
        warn "  cmake --build . --config Release --parallel"
    } else {
        # Detect vcpkg toolchain from VCPKG_ROOT env var or ask the user.
        $vcpkgRoot = $env:VCPKG_ROOT
        if (-not $vcpkgRoot) {
            $vcpkgRoot = Read-Host "  Enter path to vcpkg root (e.g. C:\tools\vcpkg), or leave blank to skip"
        }

        $buildDir = Join-Path $ScriptDir "app\build"
        if (-not (Test-Path $buildDir)) {
            New-Item -ItemType Directory -Path $buildDir | Out-Null
        }

        # Build the cmake argument list.
        $cmakeConfigArgs = @(
            (Join-Path $ScriptDir "app"),   # source dir (absolute, avoids relative-path issues)
            "-DCMAKE_BUILD_TYPE=Release"
        )
        if ($vcpkgRoot -and (Test-Path $vcpkgRoot)) {
            $toolchain = Join-Path $vcpkgRoot "scripts\buildsystems\vcpkg.cmake"
            if (Test-Path $toolchain) {
                $cmakeConfigArgs += "-DCMAKE_TOOLCHAIN_FILE=$toolchain"
                $cmakeConfigArgs += "-DVCPKG_TARGET_TRIPLET=x64-windows"
                success "Using vcpkg toolchain: $toolchain"
            } else {
                warn "vcpkg root found but scripts\buildsystems\vcpkg.cmake missing. Continuing without toolchain."
            }
        }

        Push-Location $buildDir
        try {
            Write-Host "  Running cmake configure..."
            & cmake.exe @cmakeConfigArgs
            if ($LASTEXITCODE -ne 0) {
                throw "cmake configure failed (exit $LASTEXITCODE). Check missing dependencies above."
            }

            Write-Host "  Running cmake build..."
            & cmake.exe --build . --config Release --parallel
            if ($LASTEXITCODE -ne 0) {
                throw "cmake build failed (exit $LASTEXITCODE)."
            }

            success "C++ application built: app\build\Release\pose3d.exe"
        } catch {
            warn "C++ build failed: $_"
            warn "Make sure all vcpkg packages are installed:"
            warn "  vcpkg install opencv zeromq cppzmq nlohmann-json gtest"
        } finally {
            Pop-Location
        }
    }
}

# -------------------------------------------------------
# Step 4: Export YOLO model to ONNX
# -------------------------------------------------------
Write-Host ""
Write-Host "-----------------------------------------"
Write-Host " Step 4: YOLO Model (ONNX export)"
Write-Host "-----------------------------------------"

$onnxModel = Join-Path $ScriptDir "yolov8n-pose.onnx"
if (Test-Path $onnxModel) {
    success "YOLO model already exists: yolov8n-pose.onnx"
} else {
    $exportModel = Read-Host "  Export YOLO model to ONNX now? [Y/n]"
    if ($exportModel -notmatch "^[Nn]$") {
        Write-Host "  Exporting YOLO model..."
        $exportExe = Join-Path $ScriptDir ".venv\Scripts\export-yolo-onnx.exe"
        if (-not (Test-Path $exportExe)) {
            warn "export-yolo-onnx.exe not found at $exportExe"
            warn "Activate the venv and run: export-yolo-onnx"
        } else {
            & $exportExe
            if ($LASTEXITCODE -eq 0) {
                success "YOLO model exported: yolov8n-pose.onnx"
            } else {
                warn "Export failed (exit $LASTEXITCODE). Activate the venv and run: export-yolo-onnx"
            }
        }
    }
}

# -------------------------------------------------------
# Done
# -------------------------------------------------------
Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host " Installation Complete!" -ForegroundColor Green
Write-Host "========================================="
Write-Host ""
Write-Host "Activate the environment in a new terminal:"
Write-Host "  .venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "Available commands:"
Write-Host ""
Write-Host "  Calibration:"
Write-Host "    detect-cameras"
Write-Host "    calibrate-intrinsic <camera_id>"
Write-Host "    calibrate-extrinsic <cam1> <cam2> ..."
Write-Host "    calibrate-temporal  <cam1> <cam2> ..."
Write-Host "    visualize-calibration <cam1> <cam2> ..."
Write-Host ""
Write-Host "  Live Pose Estimation:"
Write-Host "    live-yolo-pose-3d --cameras 0 2"
Write-Host "    live-yolo-pose-3d-stub          # Test without cameras"
Write-Host "    live-yolo-3d --cameras 0 2      # Object detection mode"
Write-Host ""
Write-Host "  C++ Application (if built):"
Write-Host "    app\build\Release\pose3d.exe --cameras 0 2"
Write-Host "    app\build\Release\pose3d.exe --stub --views 5 8"
Write-Host ""
Write-Host "  Analysis:"
Write-Host "    analyze-recording <recording_dir>"
Write-Host "    view-3d-data <data.json>"
Write-Host ""
Write-Host "Quick start:"
Write-Host "  .venv\Scripts\Activate.ps1"
Write-Host "  detect-cameras"
