; Pose3D Installer - Inno Setup Script
; Build: ISCC.exe setup.iss   (from the installer\ directory)
; Requires Inno Setup 6:  winget install JRSoftware.InnoSetup

#define AppName      "Pose3D"
#define AppVersion   "0.3.1"
#define AppPublisher "Pose3D Project"
#define AppURL       "https://gitlab.com/KhrTim/stable-position"

[Setup]
AppId={{A1B2C3D4-E5F6-4A5B-8C9D-0E1F2A3B4C5D}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
LicenseFile=License.txt
OutputDir=output
OutputBaseFilename=Pose3DSetup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=120
PrivilegesRequired=admin
SetupLogging=yes
MinVersion=10.0.17763

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"

[Dirs]
; Grant write access so normal users can save calibration data, ONNX models, recordings etc.
Name: "{app}";                  Permissions: users-modify
Name: "{app}\calibration_data"; Permissions: users-modify

[Files]
; Python source (exclude __pycache__ and .pyc files)
Source: "..\src\pose3d\*";     DestDir: "{app}\src\pose3d"; Flags: recursesubdirs ignoreversion; Excludes: "*.pyc,__pycache__"
Source: "..\bin\*";            DestDir: "{app}\bin";        Flags: recursesubdirs ignoreversion; Excludes: "*.pyc,__pycache__"
Source: "..\tools\*";          DestDir: "{app}\tools";      Flags: recursesubdirs ignoreversion; Excludes: "*.pyc,__pycache__"

; App C++ source only (no build artifacts)
Source: "..\app\CMakeLists.txt";         DestDir: "{app}\app"; Flags: ignoreversion
Source: "..\app\include\*";              DestDir: "{app}\app\include"; Flags: recursesubdirs ignoreversion
Source: "..\app\src\*";                  DestDir: "{app}\app\src";     Flags: recursesubdirs ignoreversion

; Root config files
Source: "..\pyproject.toml";    DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements.txt";  DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md";         DestDir: "{app}"; Flags: ignoreversion
Source: "..\installer_gui.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pose3d_gui.py";    DestDir: "{app}"; Flags: ignoreversion

; Installer helper scripts
Source: "scripts\install_packages.ps1"; DestDir: "{app}\installer"; Flags: ignoreversion
Source: "scripts\setup_vcpkg.ps1";      DestDir: "{app}\installer"; Flags: ignoreversion
Source: "scripts\build_cpp.ps1";        DestDir: "{app}\installer"; Flags: ignoreversion
Source: "scripts\setup_python.ps1";     DestDir: "{app}\installer"; Flags: ignoreversion

[Icons]
; Start Menu
Name: "{group}\Pose3D";             Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\pose3d_gui.py"""; WorkingDir: "{app}"
Name: "{group}\Pose3D Installer";   Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-ExecutionPolicy Bypass -File ""{app}\installer_gui.ps1"""; WorkingDir: "{app}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"

; Desktop shortcut – opens the GUI control panel (task-gated)
Name: "{commondesktop}\Pose3D"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\pose3d_gui.py"""; WorkingDir: "{app}"; Tasks: desktopicon

[UninstallDelete]
; Directories created post-install (not tracked by Inno Setup's file list)
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\app\build"
Type: filesandordirs; Name: "{app}\app\packages"
Type: filesandordirs; Name: "{app}\pose3d.egg-info"
Type: filesandordirs; Name: "{app}\calibration_data"

[Code]

// ================================================================
// Global option variables set by custom wizard pages
// ================================================================
var
  CompPageID:   Integer;
  VcpkgPageID:  Integer;

  ChkPython:    TNewCheckBox;
  ChkGit:       TNewCheckBox;
  ChkCMake:     TNewCheckBox;
  ChkVS:        TNewCheckBox;
  ChkVcpkg:     TNewCheckBox;
  ChkBuildCpp:  TNewCheckBox;
  ChkOnnx:      TNewCheckBox;

  EdVcpkgPath:  TNewEdit;
  LogMemo:      TNewMemo;
  PagesCreated: Boolean;


// ================================================================
// Helper: convert Boolean to 'True'/'False' string
// ================================================================
function BoolToStr(B: Boolean): String;
begin
  if B then Result := 'True' else Result := 'False';
end;


// ================================================================
// Run a PowerShell script and append its output to LogMemo
// ================================================================
// Returns True if script succeeded (exit code 0), False otherwise.
// Uses async execution with log streaming so the installer window
// stays responsive and logs update in real time (not stage-by-stage).
function RunPSScript(ScriptPath, Args: String): Boolean;
var
  TmpLog, PermLog, ExitFile, CmdArgs: String;
  LogContent, PrevContent: AnsiString;
  ExitContent: AnsiString;
  NewText: String;
  ResultCode, ScriptExit: Integer;
begin
  Result := True;
  TmpLog   := ExpandConstant('{tmp}\ps_out.txt');
  ExitFile := ExpandConstant('{tmp}\ps_exit.txt');
  PermLog  := ExpandConstant('{app}\install.log');

  DeleteFile(TmpLog);
  DeleteFile(ExitFile);
  PrevContent := '';

  // Launch PowerShell in background (ewNoWait keeps UI responsive).
  // /V:ON enables delayed expansion so !ERRORLEVEL! captures the real exit code.
  CmdArgs := '/V:ON /C ""' + GetSystemDir + '\WindowsPowerShell\v1.0\powershell.exe"' +
             ' -NoProfile -ExecutionPolicy Bypass -File "' + ScriptPath + '" ' +
             Args + ' > "' + TmpLog + '" 2>&1 & echo !ERRORLEVEL! > "' + ExitFile + '""';

  Exec(ExpandConstant('{sys}\cmd.exe'), CmdArgs, '', SW_HIDE, ewNoWait, ResultCode);

  // Poll: stream new log content to memo while script runs
  while not FileExists(ExitFile) do
  begin
    Sleep(800);
    WizardForm.Refresh;
    if LoadStringFromFile(TmpLog, LogContent) then
    begin
      if Length(LogContent) > Length(PrevContent) then
      begin
        NewText := Copy(String(LogContent), Length(PrevContent) + 1,
                        Length(LogContent) - Length(PrevContent));
        LogMemo.Text := LogMemo.Text + NewText;
        SendMessage(LogMemo.Handle, 277, 7, 0);  // WM_VSCROLL SB_BOTTOM
        PrevContent := LogContent;
      end;
    end;
  end;

  // Final flush - small delay for any buffered output
  Sleep(500);
  if LoadStringFromFile(TmpLog, LogContent) then
  begin
    if Length(LogContent) > Length(PrevContent) then
    begin
      NewText := Copy(String(LogContent), Length(PrevContent) + 1,
                      Length(LogContent) - Length(PrevContent));
      LogMemo.Text := LogMemo.Text + NewText;
      SendMessage(LogMemo.Handle, 277, 7, 0);
    end;
    // Persist to install.log
    SaveStringToFile(PermLog, '=== ' + ScriptPath + ' ===' + #13#10, True);
    SaveStringToFile(PermLog, LogContent, True);
    SaveStringToFile(PermLog, #13#10, True);
  end;

  // Read exit code from marker file
  if LoadStringFromFile(ExitFile, ExitContent) then
  begin
    ScriptExit := StrToIntDef(Trim(String(ExitContent)), -1);
    if ScriptExit <> 0 then
    begin
      Result := False;
      LogMemo.Lines.Add('[EXIT CODE ' + IntToStr(ScriptExit) + ']');
      SaveStringToFile(PermLog, '[EXIT CODE ' + IntToStr(ScriptExit) + ']' + #13#10, True);
    end;
  end;

  DeleteFile(TmpLog);
  DeleteFile(ExitFile);
end;


// ================================================================
// Create custom wizard pages
// ================================================================
procedure CreateCustomPages;
var
  CompPage:  TWizardPage;
  VcpkgPage: TWizardPage;
  Lbl:       TNewStaticText;
  Y:         Integer;
begin
  // ---- Page: Component Selection ----
  CompPage := CreateCustomPage(wpLicense,
    'Select Components',
    'Choose what to install. Uncheck anything you want to skip.');
  CompPageID := CompPage.ID;

  Lbl := TNewStaticText.Create(CompPage);
  Lbl.Caption    := 'Packages  (installed via winget)';
  Lbl.Font.Style := [fsBold];
  Lbl.SetBounds(0, 0, CompPage.SurfaceWidth, 16);
  Lbl.Parent := CompPage.Surface;

  Y := 20;
  ChkPython := TNewCheckBox.Create(CompPage);
  ChkPython.Caption := 'Python 3.11';
  ChkPython.Checked := True;
  ChkPython.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkPython.Parent := CompPage.Surface;

  Y := Y + 22;
  ChkGit := TNewCheckBox.Create(CompPage);
  ChkGit.Caption := 'Git for Windows  (required by vcpkg)';
  ChkGit.Checked := True;
  ChkGit.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkGit.Parent := CompPage.Surface;

  Y := Y + 22;
  ChkCMake := TNewCheckBox.Create(CompPage);
  ChkCMake.Caption := 'CMake 3.15+  (required for C++ build)';
  ChkCMake.Checked := True;
  ChkCMake.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkCMake.Parent := CompPage.Surface;

  Y := Y + 22;
  ChkVS := TNewCheckBox.Create(CompPage);
  ChkVS.Caption := 'Visual Studio Build Tools 2022  (required for C++ build)';
  ChkVS.Checked := True;
  ChkVS.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkVS.Parent := CompPage.Surface;

  Y := Y + 32;
  Lbl := TNewStaticText.Create(CompPage);
  Lbl.Caption    := 'Build steps  (run automatically in background)';
  Lbl.Font.Style := [fsBold];
  Lbl.SetBounds(0, Y, CompPage.SurfaceWidth, 16);
  Lbl.Parent := CompPage.Surface;

  Y := Y + 20;
  ChkVcpkg := TNewCheckBox.Create(CompPage);
  ChkVcpkg.Caption := 'Setup vcpkg + C++ libraries  (OpenCV, ZeroMQ, nlohmann-json...)';
  ChkVcpkg.Checked := True;
  ChkVcpkg.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkVcpkg.Parent := CompPage.Surface;

  Y := Y + 22;
  ChkBuildCpp := TNewCheckBox.Create(CompPage);
  ChkBuildCpp.Caption := 'Build C++ applications  (pose3d.exe + aruco_pose.exe)';
  ChkBuildCpp.Checked := True;
  ChkBuildCpp.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkBuildCpp.Parent := CompPage.Surface;

  Y := Y + 22;
  ChkOnnx := TNewCheckBox.Create(CompPage);
  ChkOnnx.Caption := 'Export YOLO ONNX model  (yolov8n-pose.onnx)';
  ChkOnnx.Checked := True;
  ChkOnnx.SetBounds(8, Y, CompPage.SurfaceWidth - 8, 18);
  ChkOnnx.Parent := CompPage.Surface;

  // ---- Page: vcpkg Path ----
  VcpkgPage := CreateCustomPage(CompPageID,
    'vcpkg Configuration',
    'Specify an existing vcpkg path, or leave blank to clone fresh to C:\vcpkg.');
  VcpkgPageID := VcpkgPage.ID;

  Lbl := TNewStaticText.Create(VcpkgPage);
  Lbl.Caption := 'vcpkg root directory (leave blank to auto-install to C:\vcpkg):';
  Lbl.SetBounds(0, 8, VcpkgPage.SurfaceWidth, 16);
  Lbl.Parent := VcpkgPage.Surface;

  EdVcpkgPath := TNewEdit.Create(VcpkgPage);
  EdVcpkgPath.SetBounds(0, 28, VcpkgPage.SurfaceWidth, 23);
  EdVcpkgPath.Text := GetEnv('VCPKG_ROOT');
  EdVcpkgPath.Parent := VcpkgPage.Surface;

  Lbl := TNewStaticText.Create(VcpkgPage);
  Lbl.Caption :=
    'C++ libraries that will be installed via vcpkg:' + #13#10 +
    '  * zeromq   * cppzmq   * nlohmann-json   * gtest' + #13#10 +
    '  * triplet: x64-windows' + #13#10 + #13#10 +
    'OpenCV is downloaded as a pre-built binary (much faster).' + #13#10 + #13#10 +
    'First-time installation takes approximately 15-30 minutes.';
  Lbl.SetBounds(0, 64, VcpkgPage.SurfaceWidth, 100);
  Lbl.Parent := VcpkgPage.Surface;

  PagesCreated := True;
end;


// ================================================================
// Inno Setup event hooks
// ================================================================
procedure InitializeWizard;
begin
  PagesCreated := False;
  CreateCustomPages;

  // Live log memo on the Installing page
  LogMemo := TNewMemo.Create(WizardForm);
  LogMemo.Parent     := WizardForm.InstallingPage;
  LogMemo.SetBounds(0, 70, WizardForm.InstallingPage.Width,
                    WizardForm.InstallingPage.Height - 80);
  LogMemo.ScrollBars := ssVertical;
  LogMemo.ReadOnly   := True;
  LogMemo.Font.Name  := 'Consolas';
  LogMemo.Font.Size  := 8;
end;


function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if not PagesCreated then Exit;
  if PageID = VcpkgPageID then
    Result := not ChkVcpkg.Checked;
end;


// ================================================================
// Main installation logic (after files are copied)
// ================================================================
procedure CurStepChanged(CurStep: TSetupStep);
var
  AppDir:    String;
  ScriptDir: String;
  VcpkgRoot: String;
  Args:      String;
  VcpkgOk:  Boolean;
begin
  if CurStep <> ssPostInstall then Exit;

  AppDir    := ExpandConstant('{app}');
  ScriptDir := AppDir + '\installer';

  // Start fresh log for this installation run
  SaveStringToFile(AppDir + '\install.log', 'Pose3D Install Log - ' + GetDateTimeString('yyyy-mm-dd hh:nn:ss', '-', ':') + #13#10#13#10, False);
  VcpkgRoot := EdVcpkgPath.Text;
  VcpkgOk   := False;

  // Step 1: packages via winget
  WizardForm.StatusLabel.Caption := 'Installing packages via winget...';
  LogMemo.Lines.Add('=== Installing packages via winget ===');
  Args := '-InstallPython ' + BoolToStr(ChkPython.Checked) +
          ' -InstallGit '    + BoolToStr(ChkGit.Checked) +
          ' -InstallCMake '  + BoolToStr(ChkCMake.Checked) +
          ' -InstallVS '     + BoolToStr(ChkVS.Checked) +
          '';
  if not RunPSScript(ScriptDir + '\install_packages.ps1', Args) then
    LogMemo.Lines.Add('[WARN] Package installation had errors - continuing anyway');

  // Step 2: vcpkg
  if ChkVcpkg.Checked then begin
    WizardForm.StatusLabel.Caption := 'Setting up vcpkg and C++ libraries (this takes a while)...';
    LogMemo.Lines.Add('=== Setting up vcpkg ===');
    Args := '-InstallFolder "' + AppDir + '" -VcpkgRoot "' + VcpkgRoot + '"';
    VcpkgOk := RunPSScript(ScriptDir + '\setup_vcpkg.ps1', Args);
  end;

  // Step 3: C++ build (skip if vcpkg failed - dependencies won't be available)
  if ChkBuildCpp.Checked then begin
    if ChkVcpkg.Checked and (not VcpkgOk) then begin
      LogMemo.Lines.Add('=== Skipping C++ build (vcpkg setup failed) ===');
      LogMemo.Lines.Add('Run the Pose3D Installer from the Start Menu to retry.');
    end else begin
      WizardForm.StatusLabel.Caption := 'Building C++ application...';
      LogMemo.Lines.Add('=== Building C++ application ===');
      Args := '-InstallFolder "' + AppDir + '" -VcpkgRoot "' + VcpkgRoot + '"';
      if not RunPSScript(ScriptDir + '\build_cpp.ps1', Args) then
        LogMemo.Lines.Add('[WARN] C++ build had errors - executables may be missing');
    end;
  end;

  // Step 4: Python venv + package + ONNX
  WizardForm.StatusLabel.Caption := 'Setting up Python environment...';
  LogMemo.Lines.Add('=== Setting up Python environment ===');
  Args := '-InstallFolder "' + AppDir + '" -ExportOnnx ' + BoolToStr(ChkOnnx.Checked);
  if not RunPSScript(ScriptDir + '\setup_python.ps1', Args) then
    LogMemo.Lines.Add('[WARN] Python setup had errors - some features may not work');

  WizardForm.StatusLabel.Caption := 'Done!';
  LogMemo.Lines.Add('=== Installation complete ===');
end;


// ================================================================
// Ready memo: show summary of what will be installed
// ================================================================
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo,
  MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  S: String;
begin
  S := MemoDirInfo + NewLine + NewLine;
  S := S + 'Components selected:' + NewLine;
  if ChkPython.Checked    then S := S + Space + 'Python 3.11' + NewLine;
  if ChkGit.Checked       then S := S + Space + 'Git for Windows' + NewLine;
  if ChkCMake.Checked     then S := S + Space + 'CMake 3.15+' + NewLine;
  if ChkVS.Checked        then S := S + Space + 'VS Build Tools 2022' + NewLine;
  if ChkVcpkg.Checked     then S := S + Space + 'vcpkg + C++ libraries' + NewLine;
  if ChkBuildCpp.Checked  then S := S + Space + 'Build C++ applications (pose3d.exe + aruco_pose.exe)' + NewLine;
  if ChkOnnx.Checked      then S := S + Space + 'Export YOLO ONNX model' + NewLine;
  S := S + NewLine + MemoGroupInfo + NewLine + MemoTasksInfo;
  Result := S;
end;
