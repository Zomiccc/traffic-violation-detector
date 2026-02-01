# Start the web interface for AI Traffic Violation Detection
$root = $PSScriptRoot
$venv = Join-Path $root ".venv\Scripts\Activate.ps1"
if (Test-Path $venv) { & $venv }
Write-Host "Starting web interface at http://127.0.0.1:5000"
Write-Host "Open that URL in your browser to upload videos and run detection."
python (Join-Path $root "app.py")
