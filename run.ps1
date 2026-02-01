# Run AI Traffic Violation Detection
# Usage: .\run.ps1 path\to\video.mp4
#        .\run.ps1 video.mp4 --speed-limit 60

$venv = Join-Path $PSScriptRoot ".venv"
$activate = Join-Path $venv "Scripts\Activate.ps1"
if (Test-Path $activate) {
    & $activate
}
python (Join-Path $PSScriptRoot "run.py") @args
