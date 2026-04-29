#Requires -Version 5.1
<#
.SYNOPSIS
    Pose3D GUI Installer   -   Multi-Camera 3D Pose Estimation Toolkit

.DESCRIPTION
    Wizard-style Windows GUI installer with two phases:
      Phase 1   -   Generates a UniGetUI bundle and opens it for package installs
                  (Python, Git, CMake, VS Build Tools, Tesseract, UniGetUI itself)
      Phase 2   -   Runs vcpkg, NuGet/ONNX-RT, cmake configure+build, YOLO export
                  in a background thread while showing a real-time log

.NOTES
    Set-ExecutionPolicy RemoteSigned -Scope CurrentUser   # one-time if needed
    .\installer_gui.ps1
#>

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

$ScriptDir = $PSScriptRoot
if (-not $ScriptDir) { $ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path }

# ---------------------------------------------------------------------------
# Shared state for background runspace
# ---------------------------------------------------------------------------
$SharedLog    = [System.Collections.Concurrent.ConcurrentQueue[string]]::new()
$SharedStatus = [hashtable]::Synchronized(@{ Done = $false; Failed = $false; CurrentTask = '' })

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
$ColBg      = [System.Drawing.Color]::FromArgb(30, 30, 30)
$ColPanel   = [System.Drawing.Color]::FromArgb(45, 45, 48)
$ColAccent  = [System.Drawing.Color]::FromArgb(0, 122, 204)
$ColText    = [System.Drawing.Color]::White
$ColMuted   = [System.Drawing.Color]::FromArgb(180, 180, 180)
$ColSuccess = [System.Drawing.Color]::FromArgb(78, 201, 176)
$ColWarn    = [System.Drawing.Color]::FromArgb(255, 205, 0)
$ColError   = [System.Drawing.Color]::FromArgb(240, 71, 71)

# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------
function New-Btn {
    param($Text, $X, $Y, $W = 120, $H = 36, [switch]$Primary)
    $b = New-Object System.Windows.Forms.Button
    $b.Text = $Text; $b.Location = [System.Drawing.Point]::new($X,$Y)
    $b.Size = [System.Drawing.Size]::new($W,$H)
    $b.FlatStyle = 'Flat'; $b.Font = [System.Drawing.Font]::new('Segoe UI',9)
    $b.ForeColor = $ColText; $b.Cursor = [System.Windows.Forms.Cursors]::Hand
    if ($Primary) { $b.BackColor = $ColAccent; $b.FlatAppearance.BorderColor = $ColAccent }
    else          { $b.BackColor = [System.Drawing.Color]::FromArgb(62,62,66)
                    $b.FlatAppearance.BorderColor = [System.Drawing.Color]::FromArgb(80,80,84) }
    return $b
}

function New-Lbl {
    param($Text,$X,$Y,$W,$H,$Font=$null,$Color=$null)
    $l = New-Object System.Windows.Forms.Label
    $l.Text=$Text; $l.Location=[System.Drawing.Point]::new($X,$Y)
    $l.Size=[System.Drawing.Size]::new($W,$H)
    $l.ForeColor = if($Color){$Color}else{$ColText}
    $l.BackColor = [System.Drawing.Color]::Transparent
    $l.Font = if($Font){$Font}else{[System.Drawing.Font]::new('Segoe UI',9)}
    return $l
}

function New-Chk {
    param($Text,$X,$Y,$W,$H,[switch]$Unchecked)
    $c = New-Object System.Windows.Forms.CheckBox
    $c.Text=$Text; $c.Location=[System.Drawing.Point]::new($X,$Y)
    $c.Size=[System.Drawing.Size]::new($W,$H); $c.Checked=(-not $Unchecked)
    $c.ForeColor=$ColText; $c.BackColor=[System.Drawing.Color]::Transparent
    $c.Font=[System.Drawing.Font]::new('Segoe UI',9); $c.FlatStyle='Flat'
    return $c
}

# ---------------------------------------------------------------------------
# Main form
# ---------------------------------------------------------------------------
$form = New-Object System.Windows.Forms.Form
$form.Text = 'Pose3D Installer v0.2.0'
$form.Size = [System.Drawing.Size]::new(780,560)
$form.StartPosition = 'CenterScreen'; $form.BackColor = $ColBg
$form.ForeColor = $ColText; $form.FormBorderStyle = 'FixedSingle'
$form.MaximizeBox = $false; $form.Icon = [System.Drawing.SystemIcons]::Application

# Header
$hdr = New-Object System.Windows.Forms.Panel
$hdr.Location=[System.Drawing.Point]::new(0,0); $hdr.Size=[System.Drawing.Size]::new(780,80)
$hdr.BackColor=$ColPanel
$hdr.Controls.Add((New-Lbl 'Pose3D Installer' 20 12 500 32 ([System.Drawing.Font]::new('Segoe UI',18,[System.Drawing.FontStyle]::Bold))))
$hdr.Controls.Add((New-Lbl 'Multi-Camera 3D Pose Estimation Toolkit   -   v0.2.0' 20 46 600 20 $null $ColMuted))
$stepLbl = New-Lbl 'Step 1 of 5' 650 28 110 24 $null $ColMuted
$hdr.Controls.Add($stepLbl)

$stripe = New-Object System.Windows.Forms.Panel
$stripe.Location=[System.Drawing.Point]::new(0,77); $stripe.Size=[System.Drawing.Size]::new(780,3)
$stripe.BackColor=$ColAccent

$form.Controls.AddRange(@($hdr,$stripe))

# Nav bar
$nav = New-Object System.Windows.Forms.Panel
$nav.Location=[System.Drawing.Point]::new(0,484); $nav.Size=[System.Drawing.Size]::new(780,38)
$nav.BackColor=$ColPanel
$btnBack   = New-Btn '<- Back'  530 1 100 36
$btnNext   = New-Btn 'Next ->'  640 1 110 36 -Primary
$btnCancel = New-Btn 'Cancel'  420 1 100 36
$nav.Controls.AddRange(@($btnBack,$btnNext,$btnCancel))
$form.Controls.Add($nav)

# Pages
$pageY=83; $pageH=400
$pages = @()
function New-Page {
    $p = New-Object System.Windows.Forms.Panel
    $p.Location=[System.Drawing.Point]::new(0,$pageY)
    $p.Size=[System.Drawing.Size]::new(780,$pageH)
    $p.BackColor=$ColBg; $p.Visible=$false
    $form.Controls.Add($p); return $p
}

$pg1 = New-Page   # Welcome
$pg2 = New-Page   # Components
$pg3 = New-Page   # UniGetUI phase
$pg4 = New-Page   # Build phase
$pg5 = New-Page   # Finish
$pages = @($pg1,$pg2,$pg3,$pg4,$pg5)
$stepTitles = @(
    'Step 1 of 5  -  Welcome',
    'Step 2 of 5  -  Select Components',
    'Step 3 of 5  -  Package Installation',
    'Step 4 of 5  -  Build',
    'Step 5 of 5  -  Done'
)

$script:curPage = 0
function Show-Page($i) {
    foreach($p in $pages){$p.Visible=$false}
    $pages[$i].Visible=$true; $script:curPage=$i
    $stepLbl.Text=$stepTitles[$i]
    $btnBack.Enabled = ($i -gt 0 -and $i -lt 3)
    $btnCancel.Visible = ($i -lt 4)
    if($i -eq 4){ $btnNext.Text='Finish'; $btnCancel.Visible=$false }
    else         { $btnNext.Text='Next ->' }
}

# ===========================================================================
# PAGE 1   -   Welcome
# ===========================================================================
$pg1.Controls.Add((New-Lbl 'Welcome' 30 20 500 36 ([System.Drawing.Font]::new('Segoe UI',16,[System.Drawing.FontStyle]::Bold))))
$w1txt = New-Object System.Windows.Forms.RichTextBox
$w1txt.Location=[System.Drawing.Point]::new(30,65); $w1txt.Size=[System.Drawing.Size]::new(720,305)
$w1txt.BackColor=$ColBg; $w1txt.ForeColor=$ColText
$w1txt.Font=[System.Drawing.Font]::new('Segoe UI',10); $w1txt.ReadOnly=$true
$w1txt.BorderStyle='None'; $w1txt.ScrollBars='None'
$w1txt.Text = @"
This wizard installs everything needed to run Pose3D on Windows.

Phase 1  -  Package installation  (via UniGetUI)
  UniGetUI will open with a pre-configured bundle containing:
    *  Python 3.11        *  Git for Windows
    *  CMake 3.15+        *  VS Build Tools 2022  (C++ workload)
    *  Tesseract OCR      *  UniGetUI itself  (if not already installed)
  Click 'Install All' inside UniGetUI, wait for completion, then return here.

Phase 2  -  Build  (automated, runs in background)
    *  vcpkg clone + bootstrap
    *  C++ library installs  (OpenCV, ZeroMQ, nlohmann-json, cppzmq, GTest)
    *  NuGet + ONNX Runtime  (Microsoft.AI.MachineLearning)
    *  cmake configure + build  ->  app\build\Release\pose3d.exe
    *  YOLO pose model export  ->  yolov8n-pose.onnx

Install location:  $ScriptDir

Prerequisites:  Windows 10/11 . 8 GB RAM . ~15 GB free disk . internet access
"@
$pg1.Controls.Add($w1txt)

# ===========================================================================
# PAGE 2   -   Component selection
# ===========================================================================
$pg2.Controls.Add((New-Lbl 'Select Components' 30 10 500 30 ([System.Drawing.Font]::new('Segoe UI',14,[System.Drawing.FontStyle]::Bold))))
$pg2.Controls.Add((New-Lbl 'Uncheck items you want to skip.' 30 42 720 20 $null $ColMuted))

# UniGetUI group
$grpUGUI = New-Object System.Windows.Forms.GroupBox
$grpUGUI.Text='UniGetUI packages'; $grpUGUI.Location=[System.Drawing.Point]::new(30,65)
$grpUGUI.Size=[System.Drawing.Size]::new(710,145); $grpUGUI.ForeColor=$ColAccent
$grpUGUI.Font=[System.Drawing.Font]::new('Segoe UI',9,[System.Drawing.FontStyle]::Bold)

$chkPython  = New-Chk 'Python 3.11'                                     10  20 460 22
$chkTess    = New-Chk 'Tesseract OCR  (calibrate-temporal requires it)'  10  46 460 22
$chkGit     = New-Chk 'Git for Windows  (required by vcpkg)'            10  72 460 22
$chkCmake   = New-Chk 'CMake 3.15+  (required for C++ build)'           10  98 460 22
$chkVS      = New-Chk 'VS Build Tools 2022  (required for C++ build)'   10 120 460 22

$grpUGUI.Controls.AddRange(@($chkPython,$chkTess,$chkGit,$chkCmake,$chkVS))
$pg2.Controls.Add($grpUGUI)

# Build group
$grpBuild = New-Object System.Windows.Forms.GroupBox
$grpBuild.Text='Build steps  (automated)'; $grpBuild.Location=[System.Drawing.Point]::new(30,220)
$grpBuild.Size=[System.Drawing.Size]::new(710,145); $grpBuild.ForeColor=$ColMuted
$grpBuild.Font=[System.Drawing.Font]::new('Segoe UI',9,[System.Drawing.FontStyle]::Bold)

$chkUv      = New-Chk 'uv package manager  (fast Python env tool)'       10  20 460 22
$chkVcpkg   = New-Chk 'vcpkg + C++ libraries  (OpenCV, ZeroMQ...)'        10  46 460 22
$chkBuild   = New-Chk 'Build C++ application  (pose3d.exe)'              10  72 460 22
$chkOnnx    = New-Chk 'Export YOLO ONNX model  (yolov8n-pose.onnx)'     10  98 460 22

$grpBuild.Controls.AddRange(@($chkUv,$chkVcpkg,$chkBuild,$chkOnnx))
$pg2.Controls.Add($grpBuild)

# vcpkg path
$pg2.Controls.Add((New-Lbl 'Existing vcpkg root (blank = clone fresh):' 30 375 310 20 $null $ColMuted))
$txtVcpkg = New-Object System.Windows.Forms.TextBox
$txtVcpkg.Location=[System.Drawing.Point]::new(345,372); $txtVcpkg.Size=[System.Drawing.Size]::new(310,24)
$txtVcpkg.BackColor=$ColPanel; $txtVcpkg.ForeColor=$ColText; $txtVcpkg.BorderStyle='FixedSingle'
$txtVcpkg.Font=[System.Drawing.Font]::new('Segoe UI',9)
$txtVcpkg.Text = if($env:VCPKG_ROOT){$env:VCPKG_ROOT}else{''}
$pg2.Controls.Add($txtVcpkg)

# ===========================================================================
# PAGE 3   -   UniGetUI phase
# ===========================================================================
$pg3.Controls.Add((New-Lbl 'Package Installation via UniGetUI' 30 10 600 30 ([System.Drawing.Font]::new('Segoe UI',14,[System.Drawing.FontStyle]::Bold))))

$pg3StatusLbl = New-Lbl '' 30 44 700 22 $null $ColAccent
$pg3.Controls.Add($pg3StatusLbl)

$pg3InfoBox = New-Object System.Windows.Forms.RichTextBox
$pg3InfoBox.Location=[System.Drawing.Point]::new(30,74); $pg3InfoBox.Size=[System.Drawing.Size]::new(718,200)
$pg3InfoBox.BackColor=[System.Drawing.Color]::FromArgb(20,20,20); $pg3InfoBox.ForeColor=$ColText
$pg3InfoBox.Font=[System.Drawing.Font]::new('Consolas',9); $pg3InfoBox.ReadOnly=$true
$pg3InfoBox.BorderStyle='None'; $pg3InfoBox.ScrollBars='Vertical'
$pg3.Controls.Add($pg3InfoBox)

$pg3InstructBox = New-Object System.Windows.Forms.Panel
$pg3InstructBox.Location=[System.Drawing.Point]::new(30,280); $pg3InstructBox.Size=[System.Drawing.Size]::new(718,80)
$pg3InstructBox.BackColor=[System.Drawing.Color]::FromArgb(40,40,50)
$pg3InstructLbl = New-Lbl '' 10 8 700 64 ([System.Drawing.Font]::new('Segoe UI',10)) $ColText
$pg3InstructBox.Controls.Add($pg3InstructLbl)
$pg3.Controls.Add($pg3InstructBox)

$btnContinueBuild = New-Btn 'Continue to Build ->' 490 365 220 32 -Primary
$btnContinueBuild.Visible = $false
$pg3.Controls.Add($btnContinueBuild)

function Pg3-Log($msg) {
    $color = switch -Regex ($msg) {
        '^\[OK\]'   { $ColSuccess }
        '^\[WARN\]' { $ColWarn }
        '^\[ERR\]'  { $ColError }
        default     { $ColText }
    }
    $pg3InfoBox.SelectionStart=$pg3InfoBox.TextLength
    $pg3InfoBox.SelectionLength=0
    $pg3InfoBox.SelectionColor=$color
    $pg3InfoBox.AppendText("$msg`n")
    $pg3InfoBox.ScrollToCaret()
}

# ===========================================================================
# PAGE 4   -   Build phase
# ===========================================================================
$pg4.Controls.Add((New-Lbl 'Building...' 30 10 500 30 ([System.Drawing.Font]::new('Segoe UI',14,[System.Drawing.FontStyle]::Bold))))
$pg4TaskLbl = New-Lbl '' 30 44 700 20 ([System.Drawing.Font]::new('Segoe UI',9,[System.Drawing.FontStyle]::Italic)) $ColAccent
$pg4.Controls.Add($pg4TaskLbl)

$logBox = New-Object System.Windows.Forms.RichTextBox
$logBox.Location=[System.Drawing.Point]::new(30,68); $logBox.Size=[System.Drawing.Size]::new(718,270)
$logBox.BackColor=[System.Drawing.Color]::FromArgb(20,20,20); $logBox.ForeColor=$ColText
$logBox.Font=[System.Drawing.Font]::new('Consolas',9); $logBox.ReadOnly=$true
$logBox.BorderStyle='None'; $logBox.ScrollBars='Vertical'
$pg4.Controls.Add($logBox)

$progBar = New-Object System.Windows.Forms.ProgressBar
$progBar.Location=[System.Drawing.Point]::new(30,345); $progBar.Size=[System.Drawing.Size]::new(718,18)
$progBar.Style='Marquee'; $progBar.MarqueeAnimationSpeed=25
$pg4.Controls.Add($progBar)

function Add-Log($line) {
    $color = switch -Regex ($line) {
        '^\[OK\]'    { $ColSuccess }
        '^\[WARN\]'  { $ColWarn }
        '^\[ERR\]'   { $ColError }
        '^\[STEP\]'  { $ColAccent }
        default      { $ColText }
    }
    $logBox.SelectionStart=$logBox.TextLength; $logBox.SelectionLength=0
    $logBox.SelectionColor=$color; $logBox.AppendText("$line`n"); $logBox.ScrollToCaret()
}

# ===========================================================================
# PAGE 5   -   Finish
# ===========================================================================
$pg5FinishTitle = New-Lbl 'Installation Complete!' 30 20 600 36 ([System.Drawing.Font]::new('Segoe UI',16,[System.Drawing.FontStyle]::Bold)) $ColSuccess
$pg5.Controls.Add($pg5FinishTitle)

$pg5Summary = New-Object System.Windows.Forms.RichTextBox
$pg5Summary.Location=[System.Drawing.Point]::new(30,68); $pg5Summary.Size=[System.Drawing.Size]::new(718,240)
$pg5Summary.BackColor=$ColBg; $pg5Summary.ForeColor=$ColText
$pg5Summary.Font=[System.Drawing.Font]::new('Segoe UI',10); $pg5Summary.ReadOnly=$true
$pg5Summary.BorderStyle='None'; $pg5Summary.ScrollBars='None'
$pg5.Controls.Add($pg5Summary)

$btnCopyActivate = New-Btn 'Copy activation command' 30 320 220 36
$btnCopyActivate.Add_Click({
    [System.Windows.Forms.Clipboard]::SetText(".venv\Scripts\Activate.ps1")
    $btnCopyActivate.Text = 'Copied!'
    $t = New-Object System.Windows.Forms.Timer; $t.Interval=1500
    $t.Add_Tick({ $btnCopyActivate.Text='Copy activation command'; $t.Stop() })
    $t.Start()
})
$pg5.Controls.Add($btnCopyActivate)

# ===========================================================================
# UniGetUI bundle generator
# ===========================================================================
function Build-Bundle($opts) {
    $pkgList = [System.Collections.Generic.List[hashtable]]::new()

    $allPkgs = @(
        @{ Id='Python.Python.3.11';  Name='Python 3.11';              Key='Python'    }
        @{ Id='UB-Mannheim.TesseractOCR'; Name='Tesseract OCR';       Key='Tesseract' }
        @{ Id='Git.Git';             Name='Git for Windows';           Key='Git'       }
        @{ Id='Kitware.CMake';       Name='CMake';                     Key='CMake'     }
        @{ Id='Microsoft.VisualStudio.2022.BuildTools'; Name='Visual Studio Build Tools 2022'; Key='VS' }
    )

    foreach ($pkg in $allPkgs) {
        if ($opts[$pkg.Key]) { $pkgList.Add($pkg) }
    }

    if ($pkgList.Count -eq 0) { return $null }

    $items = $pkgList | ForEach-Object {
        @"
    {
      "Id": "$($_.Id)",
      "Name": "$($_.Name)",
      "Version": "",
      "Source": "winget",
      "ManagerName": "Winget",
      "InstallationOptions": {
        "SkipHashCheck": false,
        "InteractiveInstallation": false,
        "RunAsAdministrator": false,
        "CustomParameters": []
      },
      "Updates": { "UpdatesIgnored": false, "IgnoredVersion": "" }
    }
"@
    }

    $json = "{\n  `"export_version`": 2.0,\n  `"packages`": [\n" + ($items -join ",`n") + "`n  ]\n}"
    $bundlePath = Join-Path $env:TEMP 'pose3d_install.ubundle'
    [System.IO.File]::WriteAllText($bundlePath, $json, [System.Text.Encoding]::UTF8)
    return $bundlePath
}

# ===========================================================================
# Find UniGetUI exe
# ===========================================================================
function Find-UniGetUI {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\UniGetUI\UniGetUI.exe'),
        (Join-Path $env:ProgramFiles  'UniGetUI\UniGetUI.exe'),
        "${env:ProgramFiles(x86)}\UniGetUI\UniGetUI.exe"
    )
    foreach ($c in $candidates) { if (Test-Path $c) { return $c } }

    # Try PATH
    $cmd = Get-Command UniGetUI -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

# ===========================================================================
# Phase 1: launch UniGetUI
# ===========================================================================
function Start-Phase1($opts) {
    $pg3InfoBox.Clear()
    $btnNext.Enabled = $false

    # Build bundle
    $bundlePath = Build-Bundle $opts
    $needUniGetUI = ($bundlePath -ne $null)

    if (-not $needUniGetUI) {
        Pg3-Log '[OK]   No UniGetUI packages selected  -  skipping to build phase.'
        $pg3StatusLbl.Text = 'No packages selected. Click Continue.'
        $pg3InstructLbl.Text = 'All UniGetUI components were unchecked. Click Continue to proceed to the build phase.'
        $btnContinueBuild.Visible = $true
        return
    }

    # Check / install UniGetUI itself
    $uguiExe = Find-UniGetUI
    if (-not $uguiExe) {
        Pg3-Log '  UniGetUI not found  -  installing via winget...'
        $pg3StatusLbl.Text = 'Installing UniGetUI...'
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            $proc = Start-Process winget -ArgumentList @(
                'install','--id','MartiCliment.UniGetUI','--exact',
                '--silent','--accept-package-agreements','--accept-source-agreements'
            ) -Wait -PassThru -NoNewWindow
            if ($proc.ExitCode -eq 0 -or $proc.ExitCode -eq -1978335189) {
                # Reload PATH
                $m=[System.Environment]::GetEnvironmentVariable('PATH','Machine')
                $u=[System.Environment]::GetEnvironmentVariable('PATH','User')
                $env:PATH="$m;$u;$env:PATH"
                $uguiExe = Find-UniGetUI
                if ($uguiExe) { Pg3-Log "[OK]   UniGetUI installed: $uguiExe" }
                else { Pg3-Log '[WARN] UniGetUI installed but exe not found yet. Try re-running after restart.' }
            } else {
                Pg3-Log "[WARN] winget returned $($proc.ExitCode). UniGetUI may not have installed."
            }
        } else {
            Pg3-Log '[WARN] winget not available. Install UniGetUI manually: https://www.marticliment.com/unigetui/'
        }
    } else {
        Pg3-Log "[OK]   UniGetUI found: $uguiExe"
    }

    Pg3-Log "  Bundle written to: $bundlePath"

    if ($uguiExe -and (Test-Path $uguiExe)) {
        Pg3-Log '  Opening UniGetUI with bundle...'
        $pg3StatusLbl.Text = 'UniGetUI is open  -  install packages, then return here.'
        Start-Process $uguiExe -ArgumentList "`"$bundlePath`""

        $pg3InstructLbl.Text = @"
UniGetUI is now open with your selected packages.

1.  In UniGetUI, review the bundle and click 'Install All'
2.  Wait for all installations to complete
3.  Return here and click 'Continue to Build ->'
"@
        $btnContinueBuild.Visible = $true
    } else {
        $pg3StatusLbl.Text = 'Could not open UniGetUI. Install packages manually, then click Continue.'
        Pg3-Log ''
        Pg3-Log '[WARN] UniGetUI could not be launched automatically.'
        Pg3-Log '      Install these packages manually via winget:'
        foreach ($pkg in @($allPkgs | Where-Object { $opts[$_.Key] })) {
            Pg3-Log "        winget install --id $($pkg.Id) --exact --silent"
        }
        $pg3InstructLbl.Text = "UniGetUI could not be launched. Install packages manually (see log above), then click Continue to Build ->."
        $btnContinueBuild.Visible = $true
    }
}

# ===========================================================================
# Phase 2 background install script
# ===========================================================================
$buildScriptBlock = {
    param($ScriptDir, $Opts, $SharedLog, $SharedStatus)

    function Log($msg)  { $SharedLog.Enqueue($msg) }
    function OK($msg)   { Log "[OK]   $msg" }
    function WARN($msg) { Log "[WARN] $msg" }
    function ERR($msg)  { Log "[ERR]  $msg" }
    function STEP($msg) { Log "[STEP] --- $msg ---"; $SharedStatus['CurrentTask']=$msg }

    function Reload-PathBG {
        $m=[System.Environment]::GetEnvironmentVariable('PATH','Machine')
        $u=[System.Environment]::GetEnvironmentVariable('PATH','User')
        $env:PATH="$m;$u;$env:PATH"
    }

    function Run-Cmd {
        param($Exe,[string[]]$Args,$WorkDir=$null)
        $si=New-Object System.Diagnostics.ProcessStartInfo
        $si.FileName=$Exe; $si.Arguments=$Args -join ' '
        $si.UseShellExecute=$false; $si.RedirectStandardOutput=$true
        $si.RedirectStandardError=$true; $si.CreateNoWindow=$true
        if($WorkDir){$si.WorkingDirectory=$WorkDir}
        $p=[System.Diagnostics.Process]::Start($si)
        $outTask=$p.StandardOutput.ReadToEndAsync()
        $errTask=$p.StandardError.ReadToEndAsync()
        $p.WaitForExit()
        foreach($line in ($outTask.Result -split "`n")){$l=$line.Trim();if($l){Log "    $l"}}
        foreach($line in ($errTask.Result -split "`n")){$l=$line.Trim();if($l){Log "    $l"}}
        return $p.ExitCode
    }

    try {
        # ----------------------------------------------------------------
        # STEP 1: uv + venv + pose3d
        # ----------------------------------------------------------------
        STEP "Python environment and pose3d package"
        Reload-PathBG

        $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
        if (-not $uvCmd) {
            $uvBin = Join-Path $env:USERPROFILE ".local\bin"
            if (Test-Path (Join-Path $uvBin "uv.exe")) {
                $env:PATH="$uvBin;$env:PATH"; $uvCmd=Get-Command uv -ErrorAction SilentlyContinue
            }
        }

        if ($Opts.Uv) {
            if ($uvCmd) { OK "uv already installed" }
            else {
                Log "  Downloading uv..."
                $uvScript=Join-Path $env:TEMP "uv-install.ps1"
                Invoke-WebRequest -Uri "https://astral.sh/uv/install.ps1" -OutFile $uvScript -UseBasicParsing
                & powershell.exe -ExecutionPolicy Bypass -File $uvScript 2>&1 | ForEach-Object {Log "    $_"}
                $uvBin=Join-Path $env:USERPROFILE ".local\bin"
                if(Test-Path(Join-Path $uvBin "uv.exe")){$env:PATH="$uvBin;$env:PATH"}
                else{Reload-PathBG}
                $uvCmd=Get-Command uv -ErrorAction SilentlyContinue
                if($uvCmd){OK "uv installed"}else{WARN "uv not in PATH; will fall back to pip"}
            }
        }

        $venvDir=Join-Path $ScriptDir ".venv"
        if(-not(Test-Path $venvDir)){
            Log "  Creating virtual environment..."
            if($uvCmd){ $ec=Run-Cmd "uv" @("venv",$venvDir) }
            else{
                $pyExe=$null; $tmp=Get-Command python -EA SilentlyContinue; if($tmp){$pyExe=$tmp.Source}
                if(-not $pyExe){$tmp=Get-Command python3 -EA SilentlyContinue; if($tmp){$pyExe=$tmp.Source}}
                if(-not $pyExe){throw "Python not found on PATH"}
                $ec=Run-Cmd $pyExe @("-m","venv",$venvDir)
            }
            if($ec -ne 0){throw "venv creation failed (exit $ec)"}
        } else { OK "Virtual environment already exists" }

        Log "  Installing pose3d package (editable)..."
        if($uvCmd){
            $ec=Run-Cmd "uv" @("pip","install","--python",(Join-Path $venvDir "Scripts\python.exe"),"-e",$ScriptDir)
        } else {
            $ec=Run-Cmd (Join-Path $venvDir "Scripts\pip.exe") @("install","-e",$ScriptDir)
        }
        if($ec -ne 0){throw "pip install failed (exit $ec)"}
        OK "pose3d package installed with all entry points"

        # ----------------------------------------------------------------
        # STEP 2: vcpkg
        # ----------------------------------------------------------------
        STEP "vcpkg and C++ libraries"
        $vcpkgRoot=$Opts.VcpkgPath; $vcpkgExe=$null
        if($Opts.Vcpkg){
            Reload-PathBG
            if(-not $vcpkgRoot){$vcpkgRoot=$env:VCPKG_ROOT}
            if(-not $vcpkgRoot){$vcpkgRoot="C:\vcpkg"}

            if(Test-Path(Join-Path $vcpkgRoot "vcpkg.exe")){
                OK "vcpkg already at $vcpkgRoot"
                $vcpkgExe=Join-Path $vcpkgRoot "vcpkg.exe"
            } else {
                if(-not(Get-Command git -EA SilentlyContinue)){
                    WARN "git not found  -  cannot clone vcpkg. Install Git and re-run."
                } else {
                    Log "  Cloning vcpkg to $vcpkgRoot..."
                    $parent=Split-Path $vcpkgRoot -Parent
                    if(-not(Test-Path $parent)){New-Item -ItemType Directory $parent|Out-Null}
                    $ec=Run-Cmd "git" @("clone","https://github.com/microsoft/vcpkg.git",$vcpkgRoot)
                    if($ec -ne 0){WARN "git clone failed (exit $ec)"}
                    else{
                        Log "  Bootstrapping vcpkg..."
                        $ec2=Run-Cmd "cmd" @("/c",(Join-Path $vcpkgRoot "bootstrap-vcpkg.bat"),"-disableMetrics") $vcpkgRoot
                        if($ec2 -ne 0){WARN "bootstrap failed (exit $ec2)"}
                        else{$vcpkgExe=Join-Path $vcpkgRoot "vcpkg.exe"; OK "vcpkg bootstrapped"}
                    }
                }
            }

            if($vcpkgExe -and (Test-Path $vcpkgExe)){
                $env:VCPKG_ROOT=$vcpkgRoot
                $pkgs=@(
                    "opencv4[core,highgui,videoio,imgproc,calib3d,aruco]:x64-windows",
                    "zeromq:x64-windows","cppzmq:x64-windows",
                    "nlohmann-json:x64-windows","gtest:x64-windows"
                )
                Log "  Installing C++ packages (15-30 min on first run)..."
                $ec=Run-Cmd $vcpkgExe (@("install")+$pkgs+@("--triplet","x64-windows")) $vcpkgRoot
                if($ec -ne 0){WARN "vcpkg install returned $ec  -  some packages may have failed"}
                else{OK "All C++ packages installed"}
                $ec=Run-Cmd $vcpkgExe @("integrate","install") $vcpkgRoot
                if($ec -eq 0){OK "vcpkg integrated"}
            } else { WARN "vcpkg.exe not found  -  skipping C++ library install" }
        } else { Log "  (skipped vcpkg)" }

        # ----------------------------------------------------------------
        # STEP 3: NuGet + ONNX Runtime
        # ----------------------------------------------------------------
        STEP "NuGet and ONNX Runtime"
        if($Opts.Build){
            $nugetExe=$null
            $nugetOnPath=Get-Command nuget -EA SilentlyContinue
            if($nugetOnPath){$nugetExe=$nugetOnPath.Source; OK "nuget.exe on PATH"}
            else{
                $nugetLocal=Join-Path $env:USERPROFILE ".nuget\nuget.exe"
                if(Test-Path $nugetLocal){$nugetExe=$nugetLocal}
                else{
                    Log "  Downloading nuget.exe..."
                    $nugetDir=Split-Path $nugetLocal; if(-not(Test-Path $nugetDir)){New-Item -ItemType Directory $nugetDir|Out-Null}
                    try{
                        Invoke-WebRequest -Uri "https://dist.nuget.org/win-x86-commandline/latest/nuget.exe" -OutFile $nugetLocal -UseBasicParsing
                        $nugetExe=$nugetLocal; OK "nuget.exe downloaded"
                    }catch{WARN "Failed to download nuget.exe: $_"}
                }
            }

            if($nugetExe){
                $pkgDir=Join-Path $ScriptDir "app\packages"
                $existing=if(Test-Path $pkgDir){
                    Get-ChildItem $pkgDir -Directory -Filter "Microsoft.AI.MachineLearning.*" -EA SilentlyContinue|Sort-Object Name|Select-Object -Last 1
                }else{$null}

                if($existing){OK "Microsoft.AI.MachineLearning already present: $($existing.Name)"}
                else{
                    Log "  Installing Microsoft.AI.MachineLearning via NuGet..."
                    if(-not(Test-Path $pkgDir)){New-Item -ItemType Directory $pkgDir|Out-Null}
                    $ec=Run-Cmd $nugetExe @("install","Microsoft.AI.MachineLearning","-OutputDirectory",$pkgDir,"-NonInteractive")
                    if($ec -ne 0){WARN "nuget install failed (exit $ec)"}
                    else{OK "Microsoft.AI.MachineLearning installed"}
                }
            }
        } else { Log "  (skipped  -  C++ build not selected)" }

        # ----------------------------------------------------------------
        # STEP 4: cmake build
        # ----------------------------------------------------------------
        STEP "Build C++ application"
        if($Opts.Build){
            Reload-PathBG
            $cmExe=$null; $tmp=Get-Command cmake -EA SilentlyContinue; if($tmp){$cmExe=$tmp.Source}
            if(-not $cmExe){
                foreach($cp in @("${env:ProgramFiles}\CMake\bin\cmake.exe","${env:ProgramFiles(x86)}\CMake\bin\cmake.exe")){
                    if(Test-Path $cp){$cmExe=$cp;break}
                }
            }
            if(-not $cmExe){
                WARN "cmake not found. Install CMake, restart, then re-run installer or build manually:"
                WARN "  cd app\build && cmake .. && cmake --build . --config Release"
            } else {
                $buildDir=Join-Path $ScriptDir "app\build"
                if(-not(Test-Path $buildDir)){New-Item -ItemType Directory $buildDir|Out-Null}
                $cmArgs=@((Join-Path $ScriptDir "app"),"-DCMAKE_BUILD_TYPE=Release")
                $vr=if($vcpkgRoot){$vcpkgRoot}else{$env:VCPKG_ROOT}
                if($vr){
                    $tc=Join-Path $vr "scripts\buildsystems\vcpkg.cmake"
                    if(Test-Path $tc){$cmArgs+="-DCMAKE_TOOLCHAIN_FILE=$tc";$cmArgs+="-DVCPKG_TARGET_TRIPLET=x64-windows"; OK "Using vcpkg toolchain"}
                }
                Log "  cmake configure..."
                $ec=Run-Cmd $cmExe $cmArgs $buildDir
                if($ec -ne 0){WARN "cmake configure failed (exit $ec)"}
                else{
                    Log "  cmake build (Release)..."
                    $ec2=Run-Cmd $cmExe @("--build",".","--config","Release","--parallel") $buildDir
                    if($ec2 -ne 0){WARN "cmake build failed (exit $ec2)"}
                    else{
                        $exePath=Join-Path $buildDir "Release\pose3d.exe"
                        if(Test-Path $exePath){OK "C++ application built: app\build\Release\pose3d.exe"}
                        else{WARN "Build completed but pose3d.exe not found where expected"}
                    }
                }
            }
        } else { Log "  (skipped C++ build)" }

        # ----------------------------------------------------------------
        # STEP 5: YOLO ONNX
        # ----------------------------------------------------------------
        STEP "YOLO ONNX model export"
        if($Opts.Onnx){
            $onnxPath=Join-Path $ScriptDir "yolov8n-pose.onnx"
            if(Test-Path $onnxPath){OK "YOLO ONNX model already exists"}
            else{
                $exportExe=Join-Path $ScriptDir ".venv\Scripts\export-yolo-onnx.exe"
                if(Test-Path $exportExe){
                    Log "  Exporting YOLO model (downloads ~6 MB)..."
                    $ec=Run-Cmd $exportExe @() $ScriptDir
                    if($ec -eq 0){OK "YOLO model exported: yolov8n-pose.onnx"}
                    else{WARN "Export failed (exit $ec). Run 'export-yolo-onnx' after activating venv."}
                } else { WARN "export-yolo-onnx.exe not found. Activate venv and run: export-yolo-onnx" }
            }
        } else { Log "  (skipped YOLO export)" }

        Log ""
        Log "[OK]   ============================================"
        Log "[OK]   Build phase complete!"
        Log "[OK]   ============================================"
        Log "  Activate venv:  .venv\Scripts\Activate.ps1"
        Log "  Quick start:    detect-cameras"

        $SharedStatus['Done']=$true
    } catch {
        Log "[ERR]  Fatal: $_"
        $SharedStatus['Done']=$true; $SharedStatus['Failed']=$true
    }
}

# ===========================================================================
# Poll timer for build phase
# ===========================================================================
$pollTimer = New-Object System.Windows.Forms.Timer; $pollTimer.Interval=150
$pollTimer.Add_Tick({
    $line=$null
    while($SharedLog.TryDequeue([ref]$line)){Add-Log $line}
    $t=$SharedStatus['CurrentTask']; if($t){$pg4TaskLbl.Text="Current task: $t"}
    if($SharedStatus['Done']){
        $pollTimer.Stop()
        $progBar.Style='Continuous'; $progBar.Value=100
        if($SharedStatus['Failed']){
            $pg4TaskLbl.Text='Build phase finished with warnings. See log.'; $pg4TaskLbl.ForeColor=$ColWarn
            $pg5FinishTitle.Text='Installation finished (with warnings)'; $pg5FinishTitle.ForeColor=$ColWarn
        } else {
            $pg4TaskLbl.Text='Done!'; $pg4TaskLbl.ForeColor=$ColSuccess
        }
        # Fill summary
        $venvOk = Test-Path(Join-Path $ScriptDir ".venv\Scripts\Activate.ps1")
        $exeOk  = Test-Path(Join-Path $ScriptDir "app\build\Release\pose3d.exe")
        $onnxOk = Test-Path(Join-Path $ScriptDir "yolov8n-pose.onnx")
        $s  = "What was installed`n==================`n`n"
        $s += if($venvOk){"[OK]  Python venv + pose3d package`n"}else{"[!!]  Python venv not found`n"}
        $s += if($exeOk) {"[OK]  C++ app: app\build\Release\pose3d.exe`n"}else{"[ ]   C++ app not built (optional)`n"}
        $s += if($onnxOk){"[OK]  YOLO ONNX: yolov8n-pose.onnx`n"}else{"[ ]   YOLO ONNX not exported (optional)`n"}
        $s += "`nActivate venv in a new terminal:`n  .venv\Scripts\Activate.ps1`n`n"
        $s += "Then run:`n  detect-cameras`n  live-yolo-pose-3d --cameras 0 1`n"
        if($exeOk){$s += "  app\build\Release\pose3d.exe --cameras 0 1`n"}
        $pg5Summary.Text=$s
        $btnNext.Enabled=$true; Show-Page 4
    }
})

function Start-Phase2($opts) {
    $SharedStatus['Done']=$false; $SharedStatus['Failed']=$false; $SharedStatus['CurrentTask']=''
    $logBox.Clear()
    $rs=[System.Management.Automation.Runspaces.RunspaceFactory]::CreateRunspace()
    $rs.ApartmentState='MTA'
    $rs.ThreadOptions=[System.Management.Automation.Runspaces.PSThreadOptions]::ReuseThread
    $rs.Open()
    $ps=[System.Management.Automation.PowerShell]::Create()
    $ps.Runspace=$rs
    $ps.AddScript($buildScriptBlock)|Out-Null
    $ps.AddArgument($ScriptDir)|Out-Null
    $ps.AddArgument($opts)|Out-Null
    $ps.AddArgument($SharedLog)|Out-Null
    $ps.AddArgument($SharedStatus)|Out-Null
    $script:BuildPS=$ps; $script:BuildRS=$rs
    $ps.BeginInvoke()|Out-Null
    $pollTimer.Start()
}

# ===========================================================================
# Capture opts once on page 2 -> 3 transition
# ===========================================================================
$script:InstallOpts = $null

$btnContinueBuild.Add_Click({
    Show-Page 3
    $btnNext.Enabled=$false
    Start-Phase2 $script:InstallOpts
})

# ===========================================================================
# Nav button handlers
# ===========================================================================
$btnNext.Add_Click({
    switch($script:curPage){
        0 { Show-Page 1 }
        1 {
            $script:InstallOpts = @{
                Python    = $chkPython.Checked
                Tesseract = $chkTess.Checked
                Git       = $chkGit.Checked
                CMake     = $chkCmake.Checked
                VS        = $chkVS.Checked
                Uv        = $chkUv.Checked
                Vcpkg     = $chkVcpkg.Checked
                Build     = $chkBuild.Checked
                Onnx      = $chkOnnx.Checked
                VcpkgPath = $txtVcpkg.Text.Trim()
            }
            Show-Page 2
            $btnNext.Enabled=$false
            $btnContinueBuild.Visible=$false
            Start-Phase1 $script:InstallOpts
        }
        4 { $form.Close() }
    }
})

$btnBack.Add_Click({ if($script:curPage -eq 1){Show-Page 0} })

$btnCancel.Add_Click({
    if($script:curPage -eq 3){
        $r=[System.Windows.Forms.MessageBox]::Show(
            "Build is in progress. Abort?","Abort",
            [System.Windows.Forms.MessageBoxButtons]::YesNo,
            [System.Windows.Forms.MessageBoxIcon]::Warning)
        if($r -eq 'Yes'){
            $pollTimer.Stop()
            if($script:BuildPS){try{$script:BuildPS.Stop()}catch{}}
            if($script:BuildRS){try{$script:BuildRS.Close()}catch{}}
            $form.Close()
        }
    } else { $form.Close() }
})

$form.Add_FormClosing({
    $pollTimer.Stop()
    if($script:BuildPS){try{$script:BuildPS.Stop()}catch{}}
    if($script:BuildRS){try{$script:BuildRS.Close()}catch{}}
})

# ===========================================================================
Show-Page 0
[void]$form.ShowDialog()
