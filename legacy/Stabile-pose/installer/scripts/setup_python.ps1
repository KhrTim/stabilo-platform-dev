param(
    [string]$InstallFolder,
    [string]$ExportOnnx = "True"
)

function Log($msg) { Write-Host "[$([datetime]::Now.ToString('HH:mm:ss'))] $msg" }

# Reload PATH so newly-installed python is visible
$m = [System.Environment]::GetEnvironmentVariable('PATH','Machine')
$u = [System.Environment]::GetEnvironmentVariable('PATH','User')
$env:PATH = "$m;$u;$env:PATH"

# Find Python - skip the MS Store stub which just prints an "install from Store" message
$pyExe = $null
foreach ($cmd in @('python', 'python3')) {
    $tmp = Get-Command $cmd -EA SilentlyContinue
    if ($tmp) {
        $candidate = $tmp.Source
        # Skip the WindowsApps stub  - it's not a real Python installation
        if ($candidate -like '*\WindowsApps\*') {
            Log "[WARN] Skipping MS Store Python stub: $candidate"
            continue
        }
        $pyExe = $candidate
        break
    }
}
# pyExe may be null here  - that's OK if uv can provide its own Python (handled below)
if ($pyExe) {
    Log "Python: $pyExe"

    # Validate Python version (pyproject.toml requires >=3.10,<3.12)
    $pyVer = & $pyExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>&1
    if ($pyVer -match '^(\d+)\.(\d+)$') {
        $major = [int]$Matches[1]; $minor = [int]$Matches[2]
        if ($major -ne 3 -or $minor -lt 10 -or $minor -ge 12) {
            Log "[WARN] Python $pyVer found but pose3d requires >=3.10,<3.12  - will use uv-managed Python"
            $pyExe = $null
        } else {
            Log "[OK] Python $pyVer is compatible"
        }
    } else {
        Log "[WARN] Could not determine Python version ($pyVer)  - will use uv-managed Python"
        $pyExe = $null
    }
} else {
    Log "[WARN] No system Python found  - will use uv-managed Python"
}

# Try uv
$uvExe = $null
$tmp = Get-Command uv -EA SilentlyContinue; if ($tmp) { $uvExe = $tmp.Source }
if (-not $uvExe) {
    $uvBin = Join-Path $env:USERPROFILE ".local\bin\uv.exe"
    if (Test-Path $uvBin) { $uvExe = $uvBin }
}

if (-not $uvExe) {
    Log "Installing uv..."
    $uvScript = Join-Path $env:TEMP "uv-install.ps1"
    try {
        Invoke-WebRequest -Uri "https://astral.sh/uv/install.ps1" -OutFile $uvScript -UseBasicParsing
        & powershell.exe -ExecutionPolicy Bypass -File $uvScript
        $uvBin = Join-Path $env:USERPROFILE ".local\bin"
        $env:PATH = "$uvBin;$env:PATH"
        $tmp = Get-Command uv -EA SilentlyContinue; if ($tmp) { $uvExe = $tmp.Source }
    } catch { Log "[WARN] uv install failed: $_" }
}

# Create venv
$venvDir = Join-Path $InstallFolder ".venv"
if (-not (Test-Path $venvDir)) {
    Log "Creating virtual environment..."
    if ($uvExe) {
        # Pin Python to >=3.10,<3.12 so uv downloads a compatible version (not latest)
        & $uvExe venv $venvDir --python '>=3.10,<3.12'
    } elseif ($pyExe) {
        & $pyExe -m venv $venvDir
    } else {
        Log "[ERR] No Python available and uv not installed  - cannot create venv"
        exit 1
    }
    if ($LASTEXITCODE -ne 0) { Log "[ERR] venv creation failed"; exit 1 }
}

# Ensure pythonw.exe exists in venv (some uv versions don't create it)
$pythonwVenv = Join-Path $venvDir "Scripts\pythonw.exe"
if (-not (Test-Path $pythonwVenv)) {
    Log "pythonw.exe missing from venv, copying from base Python..."
    $pyDir = if ($pyExe) { Split-Path $pyExe } else { $null }
    $pythonwSrc = if ($pyDir) { Join-Path $pyDir "pythonw.exe" } else { $null }
    if ($pythonwSrc -and (Test-Path $pythonwSrc)) {
        Copy-Item $pythonwSrc $pythonwVenv
        Log "[OK] Copied pythonw.exe from $pyDir into venv"
    } else {
        # Try uv's managed Python
        $uvPyHome = $null
        $cfgFile = Join-Path $venvDir "pyvenv.cfg"
        if (Test-Path $cfgFile) {
            $homeMatch = Select-String -Path $cfgFile -Pattern '^home\s*=\s*(.+)$'
            if ($homeMatch) { $uvPyHome = $homeMatch.Matches[0].Groups[1].Value.Trim() }
        }
        if ($uvPyHome -and (Test-Path (Join-Path $uvPyHome "pythonw.exe"))) {
            Copy-Item (Join-Path $uvPyHome "pythonw.exe") $pythonwVenv
            Log "[OK] Copied pythonw.exe from uv-managed Python into venv"
        } else {
            # Last resort: copy python.exe as pythonw.exe (console may briefly flash)
            $pythonVenv = Join-Path $venvDir "Scripts\python.exe"
            if (Test-Path $pythonVenv) {
                Copy-Item $pythonVenv $pythonwVenv
                Log "[WARN] No pythonw.exe found in base Python; copied python.exe as fallback"
            } else {
                Log "[ERR] Neither pythonw.exe nor python.exe found - GUI shortcut will not work"
            }
        }
    }
} else {
    Log "[OK] pythonw.exe present in venv"
}

# Install package (with retry for transient network failures)
$pipOk = $false
for ($attempt = 1; $attempt -le 3; $attempt++) {
    Log "Installing pose3d package (attempt $attempt of 3)..."
    if ($uvExe) {
        & $uvExe pip install --python (Join-Path $venvDir "Scripts\python.exe") -e $InstallFolder 2>&1 | Write-Host
    } else {
        & (Join-Path $venvDir "Scripts\pip.exe") install --retries 5 -e $InstallFolder 2>&1 | Write-Host
    }
    if ($LASTEXITCODE -eq 0) {
        $pipOk = $true
        break
    }
    Log "[WARN] pip install attempt $attempt failed (exit $LASTEXITCODE)"
    if ($attempt -lt 3) {
        Log "Waiting 10 seconds before retry..."
        Start-Sleep -Seconds 10
    }
}
if (-not $pipOk) { Log "[ERR] pip install failed after 3 attempts"; exit 1 }

# Verify that key entry points were actually created
$entryPoint = Join-Path $venvDir "Scripts\detect-cameras.exe"
if (-not (Test-Path $entryPoint)) {
    Log "[ERR] pip reported success but entry points are missing (detect-cameras.exe not found)"
    Log "       Try deleting .venv and re-running the installer"
    exit 1
}
Log "[OK] pose3d installed with all entry points"

# Export YOLO ONNX
if ($ExportOnnx -eq "True") {
    $onnxPath = Join-Path $InstallFolder "yolov8n-pose.onnx"
    if (Test-Path $onnxPath) {
        Log "[OK] YOLO ONNX model already exists"
    } else {
        $exportExe = Join-Path $venvDir "Scripts\export-yolo-onnx.exe"
        if (Test-Path $exportExe) {
            Log "Exporting YOLO model..."
            Push-Location $InstallFolder
            & $exportExe
            Pop-Location
            if ($LASTEXITCODE -eq 0) { Log "[OK] yolov8n-pose.onnx exported" }
            else { Log "[WARN] YOLO export failed - run 'export-yolo-onnx' manually" }
        } else {
            Log "[WARN] export-yolo-onnx.exe not found"
        }
    }
}

Log "Python setup complete"
Log ""
Log "To use Pose3D, open a new terminal and run:"
Log "  cd $InstallFolder"
Log "  .venv\Scripts\Activate.ps1"
Log "  detect-cameras"
exit 0
