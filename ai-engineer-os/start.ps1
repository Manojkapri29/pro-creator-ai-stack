$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
  Write-Host "==> Creating virtual environment (.venv)..."
  python -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
Write-Host "==> Starting AI Engineer OS at http://127.0.0.1:8080 (API docs: /docs)"
& .\.venv\Scripts\python.exe -m uvicorn api.server:app --host 127.0.0.1 --port 8080
