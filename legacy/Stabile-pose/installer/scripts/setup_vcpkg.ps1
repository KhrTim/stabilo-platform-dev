param(
    [string]$InstallFolder,
    [string]$VcpkgRoot = ""
)

function Log($msg) { Write-Host "[$([datetime]::Now.ToString('HH:mm:ss'))] $msg" }

# Reload PATH so newly-installed git is visible
$m = [System.Environment]::GetEnvironmentVariable('PATH','Machine')
$u = [System.Environment]::GetEnvironmentVariable('PATH','User')
$env:PATH = "$m;$u;$env:PATH"

if ([string]::IsNullOrWhiteSpace($VcpkgRoot)) { $VcpkgRoot = "C:\vcpkg" }
Log "vcpkg root: $VcpkgRoot"

$vcpkgExe = Join-Path $VcpkgRoot "vcpkg.exe"

if (Test-Path $vcpkgExe) {
    Log "[OK] vcpkg already exists"
    # Update vcpkg ports so builds use current port definitions
    Log "Updating vcpkg..."
    Push-Location $VcpkgRoot
    & git pull --depth 1 2>&1 | Out-Null
    Pop-Location
    # Re-bootstrap to match updated version
    & cmd.exe /c "`"$(Join-Path $VcpkgRoot 'bootstrap-vcpkg.bat')`" -disableMetrics" 2>&1 | Out-Null
    Log "[OK] vcpkg updated"
} else {
    if (-not (Get-Command git -EA SilentlyContinue)) {
        Log "[ERR] git not found - cannot clone vcpkg"
        exit 1
    }

    $parent = Split-Path $VcpkgRoot -Parent
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory $parent | Out-Null }

    # Remove partial clone if it exists (e.g. from a previous failed attempt)
    if ((Test-Path $VcpkgRoot) -and -not (Test-Path $vcpkgExe)) {
        Log "Removing incomplete vcpkg directory from previous attempt..."
        Remove-Item $VcpkgRoot -Recurse -Force -EA SilentlyContinue
    }

    # Clone with retry (--depth 1 for speed, network issues are common)
    $cloneOk = $false
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        Log "Cloning vcpkg (attempt $attempt of 3)..."
        & git clone --depth 1 https://github.com/microsoft/vcpkg.git "$VcpkgRoot" 2>&1
        if ($LASTEXITCODE -eq 0 -and (Test-Path (Join-Path $VcpkgRoot "bootstrap-vcpkg.bat"))) {
            $cloneOk = $true
            break
        }
        Log "[WARN] git clone attempt $attempt failed (exit $LASTEXITCODE)"
        # Clean up partial clone before retrying
        if (Test-Path $VcpkgRoot) {
            Remove-Item $VcpkgRoot -Recurse -Force -EA SilentlyContinue
        }
        if ($attempt -lt 3) {
            $delay = $attempt * 10  # 10s, 20s
            Log "Waiting $delay seconds before retry..."
            Start-Sleep -Seconds $delay
        }
    }
    if (-not $cloneOk) { Log "[ERR] git clone failed after 3 attempts"; exit 1 }
    Log "[OK] vcpkg cloned"

    Log "Bootstrapping vcpkg..."
    & cmd.exe /c "`"$(Join-Path $VcpkgRoot 'bootstrap-vcpkg.bat')`" -disableMetrics"
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $vcpkgExe)) {
        Log "[ERR] vcpkg bootstrap failed - cleaning up"
        Remove-Item "$VcpkgRoot" -Recurse -Force -EA SilentlyContinue
        exit 1
    }
    Log "[OK] vcpkg bootstrapped"
}

# Persist VCPKG_ROOT - try Machine scope (requires admin), fall back to User scope
try {
    [System.Environment]::SetEnvironmentVariable('VCPKG_ROOT', $VcpkgRoot, 'Machine')
    Log "VCPKG_ROOT set (machine-wide)"
} catch {
    [System.Environment]::SetEnvironmentVariable('VCPKG_ROOT', $VcpkgRoot, 'User')
    Log "VCPKG_ROOT set (user scope only - run as admin for machine-wide)"
}
$env:VCPKG_ROOT = $VcpkgRoot

# OpenCV is installed separately as a pre-built binary (see build_cpp.ps1)
# to avoid the 30-60 min vcpkg source compilation.
# Only install the small/fast packages via vcpkg.
$pkgs = @(
    "zeromq:x64-windows",
    "cppzmq:x64-windows",
    "nlohmann-json:x64-windows",
    "gtest:x64-windows"
)

Log "Installing C++ packages via vcpkg..."
& $vcpkgExe install @pkgs --triplet x64-windows
if ($LASTEXITCODE -ne 0) {
    Log "[ERR] vcpkg install failed (exit $LASTEXITCODE)"
    exit 1
}
Log "[OK] C++ packages installed"

& $vcpkgExe integrate install
Log "vcpkg setup complete"
exit 0
