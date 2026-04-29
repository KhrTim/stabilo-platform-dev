param(
    [string]$InstallPython = "True",
    [string]$InstallGit    = "True",
    [string]$InstallCMake  = "True",
    [string]$InstallVS     = "True"
)

function Log($msg) { Write-Host "[$([datetime]::Now.ToString('HH:mm:ss'))] $msg" }

$script:RebootRequired = $false

function Install-Via-Winget($id, $name) {
    Log "Installing $name..."
    $proc = Start-Process winget -ArgumentList @(
        'install', '--id', $id, '--exact', '--silent',
        '--accept-package-agreements', '--accept-source-agreements'
    ) -Wait -PassThru -NoNewWindow
    if ($proc.ExitCode -eq 0) {
        Log "[OK] $name"
    } elseif ($proc.ExitCode -eq 3010 -or $proc.ExitCode -eq -1978335189) {
        # 3010 = reboot required; -1978335189 (0x8A150007) = already installed / reboot pending
        Log "[OK] $name (reboot may be required)"
        $script:RebootRequired = $true
    } else {
        Log "[WARN] $name returned exit $($proc.ExitCode)"
    }
}

if (-not (Get-Command winget -EA SilentlyContinue)) {
    Log "[WARN] winget not available - skipping package installs"
    exit 0
}

if ($InstallPython -eq "True") {
    if (Get-Command python -EA SilentlyContinue) { Log "[OK] Python already installed" }
    else { Install-Via-Winget "Python.Python.3.11" "Python 3.11" }
}

if ($InstallGit -eq "True") {
    if (Get-Command git -EA SilentlyContinue) { Log "[OK] Git already installed" }
    else { Install-Via-Winget "Git.Git" "Git for Windows" }
}

if ($InstallCMake -eq "True") {
    if (Get-Command cmake -EA SilentlyContinue) { Log "[OK] CMake already installed" }
    else { Install-Via-Winget "Kitware.CMake" "CMake" }
}

if ($InstallVS -eq "True") {
    $vsWhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $found = $false
    if (Test-Path $vsWhere) {
        $p = & $vsWhere -latest -products "*" -requires "Microsoft.VisualCpp.Tools.HostX64.TargetX64" -property "installationPath" 2>$null
        if ($p) { $found = $true }
    }
    if ($found) {
        Log "[OK] VS Build Tools already installed"
    } else {
        Log "Installing VS Build Tools 2022 (10-15 min)..."
        # Kill any stale VS installer processes from a previous run (causes exit 1618)
        Get-Process -Name 'vs_*','setup','dd_*' -EA SilentlyContinue | Stop-Process -Force -EA SilentlyContinue
        Start-Sleep -Seconds 2

        # Retry loop: exit 1618 / winget -1978334974 = "another install in progress"
        $vsOk = $false
        for ($vsAttempt = 1; $vsAttempt -le 3; $vsAttempt++) {
            if ($vsAttempt -gt 1) { Log "VS Build Tools install attempt $vsAttempt of 3..." }
            # --force ensures winget runs the installer even if VS base is already registered.
            # Full command as single string so --override value stays intact.
            $proc = Start-Process winget -ArgumentList `
                'install --id Microsoft.VisualStudio.2022.BuildTools --exact --silent --accept-package-agreements --accept-source-agreements --force --override "--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended --quiet --wait --norestart"' `
                -Wait -PassThru -NoNewWindow
            if ($proc.ExitCode -eq 0) {
                Log "[OK] VS Build Tools winget finished"
                $vsOk = $true; break
            } elseif ($proc.ExitCode -eq 3010 -or $proc.ExitCode -eq -1978335189) {
                Log "[OK] VS Build Tools winget finished (reboot may be required)"
                $script:RebootRequired = $true
                $vsOk = $true; break
            } elseif ($proc.ExitCode -eq -1978334974) {
                # Another installation in progress (VS installer exit 1618)
                Log "[WARN] Another VS installation in progress - waiting 30s before retry..."
                Get-Process -Name 'vs_*','setup','dd_*' -EA SilentlyContinue | Stop-Process -Force -EA SilentlyContinue
                Start-Sleep -Seconds 30
            } else {
                Log "[WARN] VS Build Tools winget returned $($proc.ExitCode)"
                break
            }
        }
        if (-not $vsOk) { Log "[WARN] VS Build Tools install did not succeed" }

        # Verify VCTools workload is actually present
        $verified = $false
        if (Test-Path $vsWhere) {
            $p = & $vsWhere -latest -products "*" -requires "Microsoft.VisualCpp.Tools.HostX64.TargetX64" -property "installationPath" 2>$null
            if ($p) {
                Log "[OK] Verified: VC++ tools at $p"
                $verified = $true
            }
        }

        # Fallback: if winget only installed the base, use VS installer to add the workload
        if (-not $verified) {
            Log "[WARN] VC++ tools not detected after winget - trying VS installer modify..."
            $vsSetup = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\setup.exe"
            if (Test-Path $vsWhere) {
                $instPath = & $vsWhere -latest -products "*" -property "installationPath" 2>$null
            }
            if ((Test-Path $vsSetup) -and $instPath) {
                $modProc = Start-Process $vsSetup -ArgumentList @(
                    'modify', '--installPath', "`"$instPath`"",
                    '--add', 'Microsoft.VisualStudio.Workload.VCTools',
                    '--includeRecommended', '--quiet', '--wait', '--norestart'
                ) -Wait -PassThru -NoNewWindow
                if ($modProc.ExitCode -eq 0 -or $modProc.ExitCode -eq 3010) {
                    Log "[OK] VCTools workload added via VS installer modify"
                } else {
                    Log "[WARN] VS installer modify returned $($modProc.ExitCode)"
                }
            } else {
                Log "[WARN] VS installer not found - vcpkg/C++ build will likely fail"
            }
        }
    }
}

if ($script:RebootRequired) {
    Log "[WARN] One or more packages require a reboot to complete installation"
    Log "[WARN] If the C++ build fails later, try rebooting and re-running the installer"
}
Log "Package installation done"
exit 0
