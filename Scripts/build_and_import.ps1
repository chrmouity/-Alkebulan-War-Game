# Alkebulan War Game - build C++ module then run the asset pipeline.
param(
    [switch]$SkipBuild,
    [switch]$SkipPipeline
)
$ErrorActionPreference = "Stop"
$Engine = "C:\Program Files\Epic Games\UE_5.7\Engine"
$Project = "C:\Users\chris\OneDrive\Documents\Unreal Projects\Alkebulan_War_Game\Alkebulan_War_Game.uproject"
$ProjectDir = Split-Path $Project

if (-not $SkipBuild) {
    Write-Host "=== Building Alkebulan_War_GameEditor ==="
    & "$Engine\Build\BatchFiles\Build.bat" Alkebulan_War_GameEditor Win64 Development -project="$Project" -WaitMutex
    if ($LASTEXITCODE -ne 0) { throw "BUILD FAILED ($LASTEXITCODE)" }
    Write-Host "=== Build OK ==="
}

if (-not $SkipPipeline) {
    Write-Host "=== Running asset pipeline ==="
    # Full editor context (Slate initialized) so Interchange imports can run;
    # -nullrhi keeps it headless and light on RAM/GPU.
    & "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$Project" `
        -ExecutePythonScript="$ProjectDir\Scripts\awg_pipeline.py" `
        -stdout -unattended -nopause -nosplash -nullrhi -nosound `
        -log="$ProjectDir\Saved\Logs\awg_pipeline.log"
    Write-Host "=== Pipeline exit: $LASTEXITCODE ==="
}
