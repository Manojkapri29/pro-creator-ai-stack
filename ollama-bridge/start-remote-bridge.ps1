# Zero-Admin Remote Ollama Bridge Launcher for Antigravity
# Requires NO Administrator ID/password and NO npm install.
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ServerScript = Join-Path $Root "server\http.mjs"
$TokenFile = Join-Path $Root ".bridge-token"
$Port = if ($env:BRIDGE_PORT) { $env:BRIDGE_PORT } else { "8787" }
$OllamaUrl = if ($env:OLLAMA_URL) { $env:OLLAMA_URL } else { "http://127.0.0.1:11434" }

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Ollama Bridge for Remote Antigravity (Zero-Admin Setup)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Locate Node.js (no admin required)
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
  Write-Host "[ERROR] Node.js 18+ nahi mila. Portable Node.js zip user folder me extract karein ya node PATH me add karein." -ForegroundColor Red
  exit 1
}
$NodeVer = (& $NodeCmd -v).Trim()
Write-Host "[OK] Node.js found: $NodeVer ($NodeCmd)" -ForegroundColor Green

# 2. Check local Ollama
try {
  $Tags = Invoke-RestMethod -Uri "$($OllamaUrl.TrimEnd('/'))/api/tags" -Method Get -TimeoutSec 4
  $ModelNames = @($Tags.models | ForEach-Object { $_.name })
  if ($ModelNames.Count -gt 0) {
    Write-Host "[OK] Ollama running! Installed models ($($ModelNames.Count)): $($ModelNames -join ', ')" -ForegroundColor Green
  } else {
    Write-Host "[WARN] Ollama chal raha hai par koi model installed nahi hai. Run: ollama pull llama3.2" -ForegroundColor Yellow
  }
} catch {
  Write-Host "[WARN] Ollama abhi $OllamaUrl par reach nahi ho raha. Pehle Ollama app start karein." -ForegroundColor Yellow
}

# 3. Load or generate secret token (no password/login needed)
if (Test-Path $TokenFile) {
  $BridgeToken = (Get-Content $TokenFile -Raw).Trim().TrimStart([char]0xFEFF)
}
if (-not $BridgeToken) {
  $Bytes = New-Object byte[] 24
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($Bytes)
  $BridgeToken = ([System.BitConverter]::ToString($Bytes) -replace "-", "").ToLowerInvariant()
  [System.IO.File]::WriteAllText($TokenFile, $BridgeToken, (New-Object System.Text.UTF8Encoding($false)))
}

# 4. Locate or download portable cloudflared.exe into user folder (ZERO ADMIN)
$Cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
$LocalCloudflared = Join-Path $Root "cloudflared.exe"
if (-not $Cloudflared -and (Test-Path $LocalCloudflared)) {
  $Cloudflared = $LocalCloudflared
}
if (-not $Cloudflared) {
  Write-Host "[INFO] Portable cloudflared.exe download ho raha hai (no admin required)..." -ForegroundColor Yellow
  $DownloadUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  Invoke-WebRequest -Uri $DownloadUrl -OutFile $LocalCloudflared -UseBasicParsing
  $Cloudflared = $LocalCloudflared
  Write-Host "[OK] Downloaded portable cloudflared.exe -> $LocalCloudflared" -ForegroundColor Green
} else {
  Write-Host "[OK] cloudflared found: $Cloudflared" -ForegroundColor Green
}

# 5. Start local Streamable HTTP MCP server
$env:OLLAMA_URL = $OllamaUrl
$env:BRIDGE_HOST = "127.0.0.1"
$env:BRIDGE_PORT = $Port
$env:BRIDGE_TOKEN = $BridgeToken

Write-Host "[INFO] Starting Streamable HTTP MCP server on http://127.0.0.1:$Port ..." -ForegroundColor Cyan
$NodeProc = Start-Process -FilePath $NodeCmd -ArgumentList "`"$ServerScript`"" -PassThru -NoNewWindow

# Wait until /health responds
$Ready = $false
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Milliseconds 250
  try {
    $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -Method Get -TimeoutSec 2
    if ($Health.ok) { $Ready = $true; break }
  } catch {}
}
if (-not $Ready) {
  Write-Host "[ERROR] Local MCP server start nahi ho paya." -ForegroundColor Red
  if ($NodeProc -and -not $NodeProc.HasExited) { Stop-Process -Id $NodeProc.Id -Force }
  exit 1
}
Write-Host "[OK] Local MCP server healthy!" -ForegroundColor Green

# 6. Start Cloudflare Quick Tunnel and show exact Antigravity URL
Write-Host "[INFO] Opening Cloudflare HTTPS tunnel (Ctrl+C to stop)..." -ForegroundColor Cyan
Write-Host ""

$TunnelLog = Join-Path $Root ".cloudflared.log"
if (Test-Path $TunnelLog) { Remove-Item $TunnelLog -Force }

$CfProc = $null
try {
  $CfProc = Start-Process -FilePath $Cloudflared `
    -ArgumentList "tunnel", "--url", "http://127.0.0.1:$Port", "--no-autoupdate", "--logfile", "`"$TunnelLog`"" `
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

  Write-Host "============================================================" -ForegroundColor Green
  Write-Host "  READY! Yeh URL Clipboard me copy ho gaya hai:" -ForegroundColor Green
  Write-Host ""
  Write-Host "  $McpUrl" -ForegroundColor Yellow
  Write-Host ""
  Write-Host "  Antigravity me connect karne ke steps:" -ForegroundColor White
  Write-Host "  1. Left sidebar -> Plugins -> Add -> Add MCP server -> + Custom" -ForegroundColor White
  Write-Host "  2. Name: ollama-bridge" -ForegroundColor White
  Write-Host "  3. URL me upar wala link paste karke Save karein" -ForegroundColor White
  Write-Host "  4. Ek NEW conversation start karein!" -ForegroundColor White
  Write-Host ""
  Write-Host "  Note: Jab tak Ollama use karna ho, yeh window khuli rakhein." -ForegroundColor Gray
  Write-Host "  Band karne ke liye Ctrl+C dabayein." -ForegroundColor Gray
  Write-Host "============================================================" -ForegroundColor Green
  Write-Host ""

  Wait-Process -Id $CfProc.Id
} finally {
  if ($CfProc -and -not $CfProc.HasExited) { Stop-Process -Id $CfProc.Id -Force -ErrorAction SilentlyContinue }
  if ($NodeProc -and -not $NodeProc.HasExited) { Stop-Process -Id $NodeProc.Id -Force -ErrorAction SilentlyContinue }
  Write-Host "[INFO] Ollama bridge stopped." -ForegroundColor Cyan
}
