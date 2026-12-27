# Zero-Admin Jarvis Remote Bridge Launcher for Antigravity Remote (Web/Cloud/Mobile)
# Gives Antigravity Remote: Screen Capture + Open Windows + Video Watching + Ollama + Optional Full Control.
# Requires NO Windows Administrator ID/password, NO UAC prompt, and NO npm install.
param(
  [switch]$FullControl,
  [switch]$ReadOnly,
  [switch]$Update
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ServerDir = Join-Path $Root "server"
$ServerScript = Join-Path $ServerDir "http.mjs"
$TokenFile = Join-Path $Root ".bridge-token"
$Port = if ($env:BRIDGE_PORT) { $env:BRIDGE_PORT } else { "8790" }
$OllamaUrl = if ($env:OLLAMA_URL) { $env:OLLAMA_URL } else { "http://127.0.0.1:11434" }
$RawBase = "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/jarvis-remote-bridge"

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  JARVIS REMOTE BRIDGE for Antigravity Web/Cloud (Zero-Admin)" -ForegroundColor Cyan
Write-Host "  Screen Eyes + Video Watching + Local Ollama + Laptop Control" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Ensure server modules exist (supports standalone 1-line launch without git clone)
if (-not (Test-Path $ServerDir)) {
  New-Item -ItemType Directory -Path $ServerDir -Force | Out-Null
}
$ServerFiles = @("http.mjs", "windows.mjs", "video.mjs", "ollama.mjs")
foreach ($f in $ServerFiles) {
  $LocalPath = Join-Path $ServerDir $f
  if ($Update -or -not (Test-Path $LocalPath)) {
    Write-Host "[INFO] Downloading server/$f ..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri "$RawBase/server/$f" -UseBasicParsing -OutFile $LocalPath
  }
}

# 2. Locate Node.js 18+ (no admin required)
$NodeCmd = (Get-Command node -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $NodeCmd) {
  $Candidates = @(
    (Join-Path $env:LOCALAPPDATA "Programs\nodejs\node.exe"),
    "C:\Program Files\nodejs\node.exe"
  )
  foreach ($c in $Candidates) {
    if (Test-Path $c) { $NodeCmd = $c; break }
  }
}
if (-not $NodeCmd) {
  Write-Host "[ERROR] Node.js 18+ nahi mila. User-level Node.js install karein ya PATH me add karein." -ForegroundColor Red
  exit 1
}
$NodeVer = (& $NodeCmd -v).Trim()
Write-Host "[OK] Node.js found: $NodeVer ($NodeCmd)" -ForegroundColor Green

# 3. Choose Access Mode (Read-Only default vs Full Control)
$AllowControl = $false
if ($FullControl) {
  $AllowControl = $true
} elseif ($ReadOnly) {
  $AllowControl = $false
} elseif ($env:ALLOW_CONTROL -match "^(1|true|yes)$") {
  $AllowControl = $true
} else {
  Write-Host "Select Laptop Access Mode:" -ForegroundColor White
  Write-Host "  [1] Read-Only Eyes (Safe default: Screen + Videos + Windows + Files Read + Ollama)" -ForegroundColor Green
  Write-Host "  [2] Full Jarvis Control (Eyes + Apps + Mouse/Keyboard + Files Write + PowerShell)" -ForegroundColor Yellow
  Write-Host ""
  $Choice = Read-Host "Enter 1 (Read-Only) or 2 (Full Control) [Press Enter for 1]"
  if ($Choice -eq "2") {
    $AllowControl = $true
  }
}

if ($AllowControl) {
  Write-Host "[MODE] FULL JARVIS CONTROL ENABLED (18 tools) - Live audit log active!" -ForegroundColor Yellow
} else {
  Write-Host "[MODE] READ-ONLY EYES ENABLED (10 tools)" -ForegroundColor Green
}

# 4. Check local Ollama (optional, non-fatal)
try {
  $Tags = Invoke-RestMethod -Uri "$($OllamaUrl.TrimEnd('/'))/api/tags" -Method Get -TimeoutSec 3
  $ModelNames = @($Tags.models | ForEach-Object { $_.name })
  if ($ModelNames.Count -gt 0) {
    Write-Host "[OK] Local Ollama running ($($ModelNames.Count) models): $($ModelNames -join ', ')" -ForegroundColor Green
  } else {
    Write-Host "[INFO] Ollama chal raha hai par koi model installed nahi hai." -ForegroundColor Gray
  }
} catch {
  Write-Host "[INFO] Local Ollama abhi running nahi hai (screen/video/control phir bhi chalenge)." -ForegroundColor Gray
}

# 5. Load or generate 192-bit random secret token
$BridgeToken = $null
if (Test-Path $TokenFile) {
  $BridgeToken = (Get-Content $TokenFile -Raw).Trim().TrimStart([char]0xFEFF)
}
if (-not $BridgeToken) {
  $Bytes = New-Object byte[] 24
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($Bytes)
  $BridgeToken = ([System.BitConverter]::ToString($Bytes) -replace "-", "").ToLowerInvariant()
  [System.IO.File]::WriteAllText($TokenFile, $BridgeToken, (New-Object System.Text.UTF8Encoding($false)))
}

# 6. Locate or download portable cloudflared.exe into user folder (ZERO ADMIN)
$Cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
$LocalCloudflared = Join-Path $Root "cloudflared.exe"
$SiblingCloudflared = Join-Path (Split-Path -Parent $Root) "ollama-bridge\cloudflared.exe"
if (-not $Cloudflared -and (Test-Path $LocalCloudflared)) {
  $Cloudflared = $LocalCloudflared
}
if (-not $Cloudflared -and (Test-Path $SiblingCloudflared)) {
  $Cloudflared = $SiblingCloudflared
}
if (-not $Cloudflared) {
  Write-Host "[INFO] Portable cloudflared.exe download ho raha hai (zero admin)..." -ForegroundColor Yellow
  $DownloadUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
  Invoke-WebRequest -Uri $DownloadUrl -OutFile $LocalCloudflared -UseBasicParsing
  $Cloudflared = $LocalCloudflared
  Write-Host "[OK] Downloaded portable cloudflared.exe -> $LocalCloudflared" -ForegroundColor Green
} else {
  Write-Host "[OK] cloudflared found: $Cloudflared" -ForegroundColor Green
}

# 7. Start local Streamable HTTP MCP server
$env:OLLAMA_URL = $OllamaUrl
$env:BRIDGE_HOST = "127.0.0.1"
$env:BRIDGE_PORT = $Port
$env:BRIDGE_TOKEN = $BridgeToken
$env:ALLOW_CONTROL = if ($AllowControl) { "1" } else { "0" }

Write-Host "[INFO] Starting Jarvis Remote MCP server on http://127.0.0.1:$Port ..." -ForegroundColor Cyan
$NodeProc = Start-Process -FilePath $NodeCmd -ArgumentList "`"$ServerScript`"" -PassThru -NoNewWindow

# Wait until /health responds
$Ready = $false
for ($i = 0; $i -lt 24; $i++) {
  Start-Sleep -Milliseconds 250
  try {
    $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 2
    if ($Health.ok) { $Ready = $true; break }
  } catch {}
}
if (-not $Ready) {
  Write-Host "[ERROR] Local Jarvis Remote MCP server start nahi ho paya." -ForegroundColor Red
  if ($NodeProc -and -not $NodeProc.HasExited) { Stop-Process -Id $NodeProc.Id -Force }
  exit 1
}
Write-Host "[OK] Server healthy! Mode: $($Health.mode) ($($Health.toolsCount) tools)" -ForegroundColor Green

# 8. Open Cloudflare Quick Tunnel
Write-Host "[INFO] Opening Cloudflare HTTPS tunnel (Ctrl+C to stop)..." -ForegroundColor Cyan
$TunnelLog = Join-Path $Root ".cloudflared.log"
if (Test-Path $TunnelLog) { Remove-Item $TunnelLog -Force }

$CfProc = $null
try {
  $CfProc = Start-Process -FilePath $Cloudflared `
    -ArgumentList "tunnel", "--protocol", "http2", "--url", "http://127.0.0.1:$Port", "--no-autoupdate", "--logfile", "`"$TunnelLog`"" `
    -PassThru -NoNewWindow

  $PublicBase = $null
  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path $TunnelLog) {
      $Content = Get-Content $TunnelLog -Raw -ErrorAction SilentlyContinue
      if ($Content -match "https://[a-z0-9-]+\.trycloudflare\.com") {
        $PublicBase = $Matches[0]
        break
      }
    }
    if ($CfProc.HasExited) { break }
  }

  if (-not $PublicBase) {
    Write-Host "[ERROR] Cloudflare tunnel URL nahi mila. Log check karein: $TunnelLog" -ForegroundColor Red
    exit 1
  }

  $McpUrl = "$PublicBase/mcp/$BridgeToken"
  try { Set-Clipboard -Value $McpUrl } catch {}

  Write-Host ""
  Write-Host "==================================================================" -ForegroundColor Green
  Write-Host "  READY! Yeh Secret MCP URL Clipboard me copy ho gaya hai:" -ForegroundColor Green
  Write-Host ""
  Write-Host "  $McpUrl" -ForegroundColor Yellow
  Write-Host ""
  Write-Host "  Antigravity Remote (Web/Cloud/Mobile) me connect karne ke steps:" -ForegroundColor White
  Write-Host "  1. Left sidebar -> Plugins -> Add -> Add MCP server -> + Custom" -ForegroundColor White
  Write-Host "  2. Name: jarvis-laptop" -ForegroundColor White
  Write-Host "  3. URL me upar wala link paste karke Save karein" -ForegroundColor White
  Write-Host "  4. Ek NEW conversation start karein aur poochhein:" -ForegroundColor White
  Write-Host '     "Meri screen dekho aur batao kya khula hai"' -ForegroundColor Cyan
  Write-Host ""
  Write-Host "  Safety: Har tool call ka live log niche dikhega." -ForegroundColor Gray
  Write-Host "  Access turant band karne ke liye Ctrl+C dabayein ya window band karein." -ForegroundColor Gray
  Write-Host "==================================================================" -ForegroundColor Green
  Write-Host ""

  Wait-Process -Id $CfProc.Id
} finally {
  if ($CfProc -and -not $CfProc.HasExited) { Stop-Process -Id $CfProc.Id -Force -ErrorAction SilentlyContinue }
  if ($NodeProc -and -not $NodeProc.HasExited) { Stop-Process -Id $NodeProc.Id -Force -ErrorAction SilentlyContinue }
  Write-Host "[INFO] Jarvis Remote Bridge stopped. Laptop access disconnected." -ForegroundColor Cyan
}
