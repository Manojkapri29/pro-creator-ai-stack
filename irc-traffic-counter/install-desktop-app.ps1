# Zero-Admin Native Windows Desktop App Installer for Indian IRC Traffic Survey Counter
# Installs the full standalone app under %USERPROFILE%\IRC-Traffic-Counter,
# creates a custom Desktop shortcut icon + Start Menu entry, and launches the app.
# Requires NO Windows Administrator ID/password and NO UAC prompt.
param(
  [switch]$WithYolo,
  [switch]$Update,
  [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallDir = Join-Path $env:USERPROFILE "IRC-Traffic-Counter"
$RawBase = "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/irc-traffic-counter"

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  IRC Traffic Survey Counter - Native Desktop App Installer" -ForegroundColor Cyan
Write-Host "  Zero-Admin | Desktop Icon + Standalone App Window + Live Excel" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $InstallDir)) {
  New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}

# 1. Sync app files (from local repo if present, else GitHub raw)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RelFiles = @(
  "requirements.txt",
  "start-irc-counter.ps1",
  "start-irc-counter.bat",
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
  "frontend/app.js",
  "desktop/desktop_app.py",
  "desktop/make_icon.py",
  "desktop/launch-hidden.vbs"
)

foreach ($rel in $RelFiles) {
  $WinRel = $rel -replace "/", "\"
  $Dest = Join-Path $InstallDir $WinRel
  $Parent = Split-Path -Parent $Dest
  if (-not (Test-Path $Parent)) {
    New-Item -ItemType Directory -Path $Parent -Force | Out-Null
  }
  $LocalSrc = Join-Path $ScriptDir $WinRel
  $SameFile = $false
  if (Test-Path $LocalSrc) {
    $SameFile = ([System.IO.Path]::GetFullPath($LocalSrc) -ieq [System.IO.Path]::GetFullPath($Dest))
  }
  if ((Test-Path $LocalSrc) -and (-not $SameFile)) {
    Copy-Item -Path $LocalSrc -Destination $Dest -Force
  } elseif ($Update -or -not (Test-Path $Dest)) {
    Write-Host "[INFO] Downloading $rel ..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri "$RawBase/$rel" -UseBasicParsing -OutFile $Dest
  }
}
Write-Host "[OK] App files synced -> $InstallDir" -ForegroundColor Green

# 2. Locate Python 3.10+ (no admin required)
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
  Write-Host "[ERROR] Python 3.10+ nahi mila. Microsoft Store ya python.org se user-level Python install karein." -ForegroundColor Red
  exit 1
}
Write-Host "[OK] Python: $PyCmd" -ForegroundColor Green

# 3. Create isolated local venv + install dependencies
$VenvDir = Join-Path $InstallDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
  Write-Host "[INFO] Creating app virtual environment..." -ForegroundColor Yellow
  & $PyCmd @($PyArgsPrefix + @("-m", "venv", $VenvDir))
}

$DepsStamp = Join-Path $VenvDir ".deps-installed"
if ($Update -or -not (Test-Path $DepsStamp)) {
  Write-Host "[INFO] Installing app runtime (FastAPI, OpenCV, OpenPyXL, NumPy)..." -ForegroundColor Yellow
  & $VenvPython -m pip install --upgrade pip --quiet
  & $VenvPython -m pip install -r (Join-Path $InstallDir "requirements.txt") --quiet
  [System.IO.File]::WriteAllText($DepsStamp, "ok", (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "[OK] Core dependencies installed!" -ForegroundColor Green
}

if ($WithYolo) {
  Write-Host "[INFO] Installing Ultralytics YOLO AI for Indian highway CCTV detection..." -ForegroundColor Yellow
  & $VenvPython -m pip install ultralytics --quiet
  Write-Host "[OK] Ultralytics YOLO AI installed!" -ForegroundColor Green
}

# 4. Generate crisp native Windows .ico icon
$IconPath = Join-Path $InstallDir "desktop\irc_counter.ico"
& $VenvPython (Join-Path $InstallDir "desktop\make_icon.py")
Write-Host "[OK] App icon ready -> $IconPath" -ForegroundColor Green

# 5. Create Desktop Shortcut & Start Menu Shortcut (zero admin)
$WshShell = New-Object -ComObject WScript.Shell
$VbsLauncher = Join-Path $InstallDir "desktop\launch-hidden.vbs"
$WscriptExe = Join-Path $env:WINDIR "System32\wscript.exe"

$ShortcutLocations = @(
  (Join-Path ([Environment]::GetFolderPath("Desktop")) "IRC Traffic Counter.lnk"),
  (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\IRC Traffic Counter.lnk")
)

foreach ($lnkPath in $ShortcutLocations) {
  $lnkDir = Split-Path -Parent $lnkPath
  if (-not (Test-Path $lnkDir)) {
    New-Item -ItemType Directory -Path $lnkDir -Force | Out-Null
  }
  $sc = $WshShell.CreateShortcut($lnkPath)
  $sc.TargetPath = $WscriptExe
  $sc.Arguments = "`"$VbsLauncher`""
  $sc.WorkingDirectory = $InstallDir
  $sc.IconLocation = "$IconPath,0"
  $sc.Description = "Indian IRC 60-100 Hour Traffic Survey Counter & Live Excel App"
  $sc.Save()
  Write-Host "[OK] Shortcut created -> $lnkPath" -ForegroundColor Green
}

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  INSTALLED! 'IRC Traffic Counter' icon aapke Desktop par aa gaya!" -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  Desktop Icon:  $(Join-Path ([Environment]::GetFolderPath('Desktop')) 'IRC Traffic Counter.lnk')" -ForegroundColor Cyan
Write-Host "  App Folder:    $InstallDir" -ForegroundColor Cyan
Write-Host "  Excel Outputs: $(Join-Path $InstallDir 'data\exports')" -ForegroundColor Cyan
Write-Host ""

if (-not $NoLaunch) {
  Write-Host "[INFO] Launching IRC Traffic Counter Desktop App..." -ForegroundColor Yellow
  Start-Process -FilePath $WscriptExe -ArgumentList "`"$VbsLauncher`""
}
