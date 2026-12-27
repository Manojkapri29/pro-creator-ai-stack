# Zero-Admin Windows Launcher for Indian IRC 60-100 Hour Traffic Survey Counter
# Requires NO Administrator ID/password and NO UAC prompt.
param(
  [switch]$WithYolo,
  [switch]$Update,
  [int]$Port = 8795
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$RawBase = "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/irc-traffic-counter"

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  IRC Traffic Survey Counter (60-100 Hr ATCC + Live Excel)" -ForegroundColor Cyan
Write-Host "  IRC:64-1990 | IRC:106-1990 | IRC:SP:19-2020 | Zero-Admin" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Ensure app files exist (supports 1-line standalone launch without git clone)
$RelFiles = @(
  "requirements.txt",
  "backend/__init__.py",
  "backend/irc_standards.py",
  "backend/storage.py",
  "backend/excel_exporter.py",
  "backend/tracker.py",
  "backend/detector.py",
  "backend/pipeline.py",
  "backend/app.py",
  "frontend/index.html",
  "frontend/styles.css",
  "frontend/app.js"
)

foreach ($rel in $RelFiles) {
  $LocalFile = Join-Path $Root ($rel -replace "/", "\")
  $ParentDir = Split-Path -Parent $LocalFile
  if (-not (Test-Path $ParentDir)) {
    New-Item -ItemType Directory -Path $ParentDir -Force | Out-Null
  }
  if ($Update -or -not (Test-Path $LocalFile)) {
    Write-Host "[INFO] Downloading $rel ..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri "$RawBase/$rel" -UseBasicParsing -OutFile $LocalFile
  }
}

# 2. Locate Python 3.10+ (user install, py launcher, or PATH - no admin needed)
$PyCmd = $null
$PyArgsPrefix = @()
if (Get-Command python -ErrorAction SilentlyContinue) {
  $PyCmd = (Get-Command python).Source
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
  $PyCmd = (Get-Command py).Source
  $PyArgsPrefix = @("-3")
} else {
  $Candidates = @(
    (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
    (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
    (Join-Path $env:LOCALAPPDATA "Programs\Python\Python310\python.exe")
  )
  foreach ($c in $Candidates) {
    if (Test-Path $c) { $PyCmd = $c; break }
  }
}
if (-not $PyCmd) {
  Write-Host "[ERROR] Python 3.10+ nahi mila. Microsoft Store ya python.org (user install) se Python install karein." -ForegroundColor Red
  exit 1
}
Write-Host "[OK] Python found: $PyCmd" -ForegroundColor Green

# 3. Create isolated local venv (zero admin)
$VenvDir = Join-Path $Root ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
  Write-Host "[INFO] Creating local Python virtual environment..." -ForegroundColor Yellow
  & $PyCmd @($PyArgsPrefix + @("-m", "venv", $VenvDir))
}

# 4. Install dependencies into local venv
$DepsStamp = Join-Path $VenvDir ".deps-installed"
if ($Update -or -not (Test-Path $DepsStamp)) {
  Write-Host "[INFO] Installing core dependencies (FastAPI, OpenCV, OpenPyXL, NumPy)..." -ForegroundColor Yellow
  & $VenvPython -m pip install --upgrade pip --quiet
  & $VenvPython -m pip install -r (Join-Path $Root "requirements.txt")
  [System.IO.File]::WriteAllText($DepsStamp, "ok", (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "[OK] Core dependencies ready!" -ForegroundColor Green
}

if ($WithYolo) {
  Write-Host "[INFO] Installing Ultralytics YOLO for highway CCTV AI detection..." -ForegroundColor Yellow
  & $VenvPython -m pip install ultralytics
  Write-Host "[OK] Ultralytics YOLO ready!" -ForegroundColor Green
}

# 5. Launch FastAPI server and open browser UI
$Url = "http://127.0.0.1:$Port"
Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  READY! Opening IRC Traffic Survey Control Room:" -ForegroundColor Green
Write-Host "  $Url" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Live Excel outputs save automatically under:" -ForegroundColor White
Write-Host "  $(Join-Path $Root 'data')" -ForegroundColor Cyan
Write-Host "  Band karne ke liye is window me Ctrl+C dabayein." -ForegroundColor Gray
Write-Host "==================================================================" -ForegroundColor Green
Write-Host ""

Start-Job -ScriptBlock {
  param($TargetUrl)
  Start-Sleep -Seconds 2
  Start-Process $TargetUrl
} -ArgumentList $Url | Out-Null

Push-Location $Root
try {
  & $VenvPython -m uvicorn backend.app:app --host 127.0.0.1 --port $Port
} finally {
  Pop-Location
}
