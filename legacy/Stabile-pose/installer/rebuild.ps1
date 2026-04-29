# Copy fixed files to installed location (requires admin)
$src = 'C:\Users\khair\stable-position'
$dst = 'C:\Program Files (x86)\Pose3D'

Copy-Item "$src\tools\detect_cameras.py"       "$dst\tools\detect_cameras.py"       -Force
Copy-Item "$src\tools\calibrate_intrinsic.py"  "$dst\tools\calibrate_intrinsic.py"  -Force
Copy-Item "$src\tools\calibrate_extrinsic.py"  "$dst\tools\calibrate_extrinsic.py"  -Force
Copy-Item "$src\tools\calibrate_temporal.py"   "$dst\tools\calibrate_temporal.py"   -Force
Copy-Item "$src\src\pose3d\live_yolo_pose.py"  "$dst\src\pose3d\live_yolo_pose.py"  -Force
Write-Host "Files copied."

# Rebuild installer
$outDir = "$src\installer\output"
$oldExe = "$outDir\Pose3DSetup.exe"
$bakExe = "$outDir\Pose3DSetup.exe.bak"
if (Test-Path $oldExe) {
    Remove-Item $bakExe -ErrorAction SilentlyContinue
    Rename-Item $oldExe $bakExe -Force -ErrorAction SilentlyContinue
}
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" "$src\installer\setup.iss"
