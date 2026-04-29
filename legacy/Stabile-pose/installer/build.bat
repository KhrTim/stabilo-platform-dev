@echo off
REM Build Pose3D installer with Inno Setup
REM Install Inno Setup first:  winget install JRSoftware.InnoSetup

echo ========================================
echo  Pose3D Installer Build
echo ========================================
echo.

REM Try to find ISCC.exe
set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe"       set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
where ISCC.exe >nul 2>&1 && set ISCC=ISCC.exe

if "%ISCC%"=="" (
    echo ERROR: Inno Setup not found.
    echo.
    echo Install it with:
    echo   winget install JRSoftware.InnoSetup
    echo.
    echo Then re-run this script.
    exit /b 1
)

echo Using: %ISCC%
echo.

if not exist output mkdir output

%ISCC% setup.iss
if %ERRORLEVEL% neq 0 (
    echo.
    echo ERROR: Build failed!
    exit /b 1
)

echo.
echo ========================================
echo  Output: output\Pose3DSetup.exe
echo ========================================
echo.
echo To install silently:
echo   output\Pose3DSetup.exe /SILENT
echo.
echo To install with full UI:
echo   output\Pose3DSetup.exe
echo.
