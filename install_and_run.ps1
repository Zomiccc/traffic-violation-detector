# Install deps (if needed), create test video, run detector.
# Run from project folder: .\install_and_run.ps1

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

# Ensure venv
if (-not (Test-Path ".venv")) {
    Write-Host "Creating venv..."
    python -m venv .venv
}
.\.venv\Scripts\Activate.ps1

# Install (first time: PyTorch CPU + OpenCV can take 10–20 min on slow connections)
Write-Host "Installing dependencies (first time can take 10–20 min)..."
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# Create test video if missing
$testVideo = Join-Path $root "test_traffic_sample.mp4"
if (-not (Test-Path $testVideo)) {
    Write-Host "Creating test video..."
    python create_test_video.py
}

# Run detector
Write-Host "Running detector on test video..."
python run.py $testVideo

Write-Host "Done. Check: test_traffic_sample_annotated.mp4 and violations.csv"
