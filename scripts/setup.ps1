# One-time project setup (run from the project root: .\scripts\setup.ps1)
# Cai dat mot lan (chay tu thu muc goc: .\scripts\setup.ps1)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment / Tao moi truong ao..."
    python -m venv .venv
}

& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

New-Item -ItemType Directory -Force data\raw | Out-Null

Write-Host ""
Write-Host "Done / Xong. Next steps / Buoc tiep theo:" -ForegroundColor Green
Write-Host "  1. use-gemini-main"
Write-Host '  2. $env:PYTHONUTF8 = "1"'
Write-Host "  3. python list_models.py"
Write-Host '  4. $env:GEMINI_CHAT_MODEL = "your-model-name"'
Write-Host "  5. python ingest.py ; python chat_cli.py"
