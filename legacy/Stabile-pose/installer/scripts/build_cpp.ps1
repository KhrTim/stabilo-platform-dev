param(
    [string]$InstallFolder,
    [string]$VcpkgRoot = ""
)

function Log($msg) { Write-Host "[$([datetime]::Now.ToString('HH:mm:ss'))] $msg" }

# Reload PATH from registry so newly-installed cmake is visible
$m = [System.Environment]::GetEnvironmentVariable('PATH','Machine')
$u = [System.Environment]::GetEnvironmentVariable('PATH','User')
$env:PATH = "$m;$u;$env:PATH"

$cmExe = $null
$tmp = Get-Command cmake -EA SilentlyContinue
if ($tmp) { $cmExe = $tmp.Source }
if (-not $cmExe) {
    foreach ($c in @("${env:ProgramFiles}\CMake\bin\cmake.exe","${env:ProgramFiles(x86)}\CMake\bin\cmake.exe")) {
        if (Test-Path $c) { $cmExe = $c; break }
    }
}
if (-not $cmExe) { Log "[ERR] cmake not found"; exit 1 }
Log "cmake: $cmExe"

if ([string]::IsNullOrWhiteSpace($VcpkgRoot)) {
    $VcpkgRoot = [System.Environment]::GetEnvironmentVariable('VCPKG_ROOT','Machine')
}
if ([string]::IsNullOrWhiteSpace($VcpkgRoot)) { $VcpkgRoot = "C:\vcpkg" }

# -------------------------------------------------------------------
# Pre-built OpenCV (replaces slow vcpkg source build)
# -------------------------------------------------------------------
$opencvVer = "4.10.0"
$opencvDir = Join-Path $env:LOCALAPPDATA "Pose3D\opencv"
$opencvBuild = Join-Path $opencvDir "opencv\build"

if (Test-Path (Join-Path $opencvBuild "OpenCVConfig.cmake")) {
    Log "[OK] Pre-built OpenCV $opencvVer already present"
} else {
    $zipUrl = "https://github.com/opencv/opencv/releases/download/$opencvVer/opencv-$opencvVer-windows.exe"
    $zipFile = Join-Path $env:TEMP "opencv-$opencvVer-windows.exe"
    $minSize = 200 * 1024 * 1024  # 230MB expected, reject anything under 200MB

    # Remove corrupt/partial downloads from previous attempts
    if ((Test-Path $zipFile) -and (Get-Item $zipFile).Length -lt $minSize) {
        Log "Removing incomplete OpenCV download from previous attempt..."
        Remove-Item $zipFile -Force -EA SilentlyContinue
    }

    if (-not (Test-Path $zipFile)) {
        Log "Downloading pre-built OpenCV $opencvVer (~230 MB)..."
        # Use curl.exe (built into Windows 10+) - much more reliable for large files than Invoke-WebRequest
        $dlOk = $false
        for ($dlAttempt = 1; $dlAttempt -le 3; $dlAttempt++) {
            if ($dlAttempt -gt 1) { Log "Download attempt $dlAttempt of 3..." }
            # -L follows redirects, -C - resumes partial downloads, --retry handles transient errors
            & curl.exe -L -o "$zipFile" -C - --retry 3 --retry-delay 5 --connect-timeout 30 "$zipUrl" 2>&1 | Write-Host
            if ($LASTEXITCODE -eq 0 -and (Test-Path $zipFile) -and (Get-Item $zipFile).Length -ge $minSize) {
                $dlOk = $true; break
            }
            Log "[WARN] Download attempt $dlAttempt failed"
            Remove-Item $zipFile -Force -EA SilentlyContinue
            if ($dlAttempt -lt 3) { Start-Sleep -Seconds 5 }
        }
        if (-not $dlOk) { Log "[ERR] OpenCV download failed after 3 attempts"; exit 1 }
        Log "[OK] OpenCV downloaded ($([math]::Round((Get-Item $zipFile).Length / 1MB)) MB)"
    }

    Log "Extracting OpenCV (self-extracting archive)..."
    if (-not (Test-Path $opencvDir)) { New-Item -ItemType Directory $opencvDir | Out-Null }
    # The .exe is a self-extracting 7z; run it with -o to specify output dir
    $extractProc = Start-Process $zipFile -ArgumentList "-o`"$opencvDir`" -y" -Wait -PassThru -NoNewWindow
    if ($extractProc.ExitCode -ne 0 -or -not (Test-Path (Join-Path $opencvBuild "OpenCVConfig.cmake"))) {
        Log "[ERR] OpenCV extraction failed (exit $($extractProc.ExitCode)) - deleting corrupt download"
        Remove-Item $zipFile -Force -EA SilentlyContinue
        exit 1
    }
    Log "[OK] OpenCV $opencvVer extracted"
    # Clean up the archive
    Remove-Item $zipFile -Force -EA SilentlyContinue
}

# Pre-built OpenCV ships vc16 (VS2019) libs only. VS2022 (vc17) is ABI-compatible
# but OpenCV's cmake config looks for x64/vc17/ based on MSVC version detection.
# Create a directory junction so any MSVC version finds the libs.
$vc16Dir = Join-Path $opencvBuild "x64\vc16"
if (Test-Path $vc16Dir) {
    foreach ($vc in @("vc17", "vc15")) {
        $vcDir = Join-Path $opencvBuild "x64\$vc"
        if (-not (Test-Path $vcDir)) {
            cmd /c mklink /J "$vcDir" "$vc16Dir" 2>&1 | Out-Null
            if (Test-Path $vcDir) {
                Log "[OK] Created $vc junction -> vc16 for MSVC compatibility"
            } else {
                Log "[WARN] Failed to create $vc junction - MSVC may not find OpenCV libs"
            }
        }
    }
}

# -------------------------------------------------------------------
# Download NuGet + ONNX Runtime
# -------------------------------------------------------------------
$nugetExe = Join-Path $env:USERPROFILE ".nuget\nuget.exe"
if (-not (Test-Path $nugetExe)) {
    Log "Downloading nuget.exe..."
    $nugetDir = Split-Path $nugetExe
    if (-not (Test-Path $nugetDir)) { New-Item -ItemType Directory $nugetDir | Out-Null }
    Invoke-WebRequest -Uri "https://dist.nuget.org/win-x86-commandline/latest/nuget.exe" -OutFile $nugetExe -UseBasicParsing
}

$pkgDir = Join-Path $InstallFolder "app\packages"
$existing = if (Test-Path $pkgDir) {
    Get-ChildItem $pkgDir -Directory -Filter "Microsoft.AI.MachineLearning.*" -EA SilentlyContinue | Sort-Object Name | Select-Object -Last 1
} else { $null }

if (-not $existing) {
    Log "Installing ONNX Runtime (NuGet)..."
    if (-not (Test-Path $pkgDir)) { New-Item -ItemType Directory $pkgDir | Out-Null }
    & $nugetExe install Microsoft.AI.MachineLearning -OutputDirectory $pkgDir -NonInteractive
    if ($LASTEXITCODE -ne 0) {
        Log "[ERR] nuget install failed (exit $LASTEXITCODE)"
        exit 1
    }
    # Verify ONNX Runtime was actually installed
    $onnxDir = Get-ChildItem $pkgDir -Directory -Filter "Microsoft.AI.MachineLearning.*" -EA SilentlyContinue | Select-Object -Last 1
    if (-not $onnxDir) {
        Log "[ERR] ONNX Runtime package directory not found after install"
        exit 1
    }
    Log "[OK] ONNX Runtime installed: $($onnxDir.Name)"
} else {
    Log "[OK] ONNX Runtime already present: $($existing.Name)"
}

# -------------------------------------------------------------------
# CMake configure + build
# -------------------------------------------------------------------
$buildDir = Join-Path $env:LOCALAPPDATA "Pose3D\build"
Log "Build directory: $buildDir"
if (Test-Path (Join-Path $buildDir "CMakeCache.txt")) {
    Remove-Item (Join-Path $buildDir "CMakeCache.txt") -Force -EA SilentlyContinue
    Log "Cleared stale CMakeCache.txt"
}
if (-not (Test-Path $buildDir)) { New-Item -ItemType Directory $buildDir | Out-Null }

$appDir    = Join-Path $InstallFolder "app"
$toolchain = Join-Path $VcpkgRoot "scripts\buildsystems\vcpkg.cmake"

$cmArgs = @($appDir, "-DCMAKE_BUILD_TYPE=Release")

# Point cmake to pre-built OpenCV
$cmArgs += "-DOpenCV_DIR=$opencvBuild"

if (Test-Path $toolchain) {
    $vcpkgExe = Join-Path $VcpkgRoot "vcpkg.exe"
    if (Test-Path $vcpkgExe) {
        $installed = & $vcpkgExe list 2>&1 | Out-String
        if ($installed -match "nlohmann-json") {
            Log "[OK] vcpkg packages found"
        } else {
            Log "[WARN] vcpkg packages may be incomplete"
        }
    }
    $cmArgs += "-DCMAKE_TOOLCHAIN_FILE=$toolchain"
    $cmArgs += "-DVCPKG_TARGET_TRIPLET=x64-windows"
    Log "Using vcpkg toolchain"
} else {
    Log "[WARN] vcpkg toolchain not found at $toolchain - cmake may fail to find dependencies"
}

Log "cmake configure..."
Push-Location $buildDir
& $cmExe @cmArgs
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) { Log "[ERR] cmake configure failed (exit $rc)"; exit 1 }

Log "cmake build..."
Push-Location $buildDir
& $cmExe --build . --config Release --parallel
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) { Log "[ERR] cmake build failed (exit $rc)"; exit 1 }

# -------------------------------------------------------------------
# Copy outputs
# -------------------------------------------------------------------
$releaseDir = Join-Path $buildDir "Release"
if (-not (Test-Path $releaseDir)) { $releaseDir = $buildDir }

$destDir = Join-Path $InstallFolder "app\build\Release"
if (-not (Test-Path $destDir)) { New-Item -ItemType Directory $destDir | Out-Null }

Copy-Item (Join-Path $releaseDir "*") $destDir -Force -EA SilentlyContinue
$copiedCount = (Get-ChildItem $destDir -File -EA SilentlyContinue | Measure-Object).Count
if ($copiedCount -eq 0) {
    Log "[ERR] No files copied from build output to $destDir"
    exit 1
}

# Also copy OpenCV DLLs needed at runtime (vc16 = VS2019, vc17 = VS2022, both ABI-compatible)
$opencvBinDir = $null
foreach ($vc in @("vc16", "vc17")) {
    $candidate = Join-Path $opencvBuild "x64\$vc\bin"
    if (Test-Path $candidate) { $opencvBinDir = $candidate; break }
}
if ($opencvBinDir) {
    Copy-Item (Join-Path $opencvBinDir "*.dll") $destDir -Force -EA SilentlyContinue
    Log "[OK] OpenCV DLLs copied from $opencvBinDir"
} else {
    Log "[WARN] OpenCV bin directory not found - DLLs may be missing at runtime"
}

# Confirm individual binaries
$missingExes = @()
foreach ($exeName in @("pose3d.exe", "aruco_pose.exe")) {
    if (Test-Path (Join-Path $destDir $exeName)) {
        Log "[OK] $exeName copied to $destDir"
    } else {
        Log "[ERR] $exeName not found after build"
        $missingExes += $exeName
    }
}
if ($missingExes.Count -gt 0) {
    Log "[ERR] Missing executables: $($missingExes -join ', ')"
    exit 1
}
exit 0
