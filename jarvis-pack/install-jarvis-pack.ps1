# Antigravity "Jarvis Pack" Zero-Admin Installer for Windows
# Gives Antigravity Eyes (Windows-MCP, Playwright, Context7), Hands (DesktopCommander),
# Memory (Knowledge Graph), Local AI (Ollama Bridge), and optional Voice (VoiceMode).
# Requires NO Administrator ID/password and NO UAC elevation!
param(
  [switch]$WithVoice,
  [switch]$SkipUvInstall
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$ConfigDir = Join-Path $env:USERPROFILE ".gemini\config"
$ConfigPath = Join-Path $ConfigDir "mcp_config.json"
$OllamaDir = Join-Path $env:USERPROFILE "ollama-bridge\server"
$OllamaEntry = Join-Path $OllamaDir "index.mjs"
$RawBase = "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main"

Write-Host ""
Write-Host "==============================================================" -ForegroundColor Cyan
Write-Host "  Antigravity JARVIS PACK - Zero-Admin Installer (Windows)" -ForegroundColor Cyan
Write-Host "  Eyes + Hands + Browser + Live Docs + Memory + Ollama (+Voice)" -ForegroundColor Cyan
Write-Host "==============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Locate Node.js & npx (no admin required)
$NodeCmd = (Get-Command node -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $NodeCmd) {
  foreach ($c in @((Join-Path $env:LOCALAPPDATA "Programs\nodejs\node.exe"), "C:\Program Files\nodejs\node.exe")) {
    if (Test-Path $c) { $NodeCmd = $c; break }
  }
}
$NpxCmd = (Get-Command npx.cmd -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $NpxCmd -and $NodeCmd) {
  $CandidateNpx = Join-Path (Split-Path -Parent $NodeCmd) "npx.cmd"
  if (Test-Path $CandidateNpx) { $NpxCmd = $CandidateNpx }
}
if (-not $NodeCmd -or -not $NpxCmd) {
  Write-Host "[ERROR] Node.js 18+ (node & npx) nahi mila. User-level Node.js install karein ya PATH mein add karein." -ForegroundColor Red
  exit 1
}
Write-Host "[OK] Node.js: $(& $NodeCmd -v) ($NodeCmd)" -ForegroundColor Green
Write-Host "[OK] npx:     $NpxCmd" -ForegroundColor Green

# 2. Locate or user-install uv/uvx (ZERO ADMIN - installs into %USERPROFILE%\.local\bin)
function Find-Uvx {
  $cmd = (Get-Command uvx.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
  if ($cmd) { return $cmd }
  foreach ($c in @(
    (Join-Path $env:USERPROFILE ".local\bin\uvx.exe"),
    (Join-Path $env:USERPROFILE ".cargo\bin\uvx.exe")
  )) {
    if (Test-Path $c) { return $c }
  }
  return $null
}

$UvxCmd = Find-Uvx
if (-not $UvxCmd -and -not $SkipUvInstall) {
  Write-Host "[INFO] uv/uvx user folder mein install ho raha hai (ZERO admin required)..." -ForegroundColor Yellow
  try {
    Invoke-RestMethod "https://astral.sh/uv/install.ps1" | Invoke-Expression
    $UvxCmd = Find-Uvx
  } catch {
    Write-Host "[WARN] uv auto-install skip hua ($($_.Exception.Message)). Node-based MCPs phir bhi install honge." -ForegroundColor Yellow
  }
}
if ($UvxCmd) {
  Write-Host "[OK] uvx:     $UvxCmd" -ForegroundColor Green
} else {
  Write-Host "[WARN] uvx nahi mila - windows-mcp aur voicemode disabled mark kiye jayenge jab tak uv install na ho." -ForegroundColor Yellow
}

# 3. Ensure local ollama-bridge stdio server exists in user folder
if (-not (Test-Path $OllamaDir)) {
  New-Item -ItemType Directory -Path $OllamaDir -Force | Out-Null
}
$RepoOllamaEntry = Join-Path $RepoRoot "ollama-bridge\server\index.mjs"
$SameOllamaPath = ([System.IO.Path]::GetFullPath($RepoOllamaEntry) -ieq [System.IO.Path]::GetFullPath($OllamaEntry))
if ((Test-Path $RepoOllamaEntry) -and (-not $SameOllamaPath)) {
  Copy-Item -Path $RepoOllamaEntry -Destination $OllamaEntry -Force
  Write-Host "[OK] Synced local ollama-bridge -> $OllamaEntry" -ForegroundColor Green
} elseif (-not (Test-Path $OllamaEntry)) {
  Write-Host "[INFO] Downloading ollama-bridge/server/index.mjs..." -ForegroundColor Yellow
  Invoke-WebRequest -Uri "$RawBase/ollama-bridge/server/index.mjs" -UseBasicParsing -OutFile $OllamaEntry
  Write-Host "[OK] Downloaded ollama-bridge -> $OllamaEntry" -ForegroundColor Green
} else {
  Write-Host "[OK] Existing ollama-bridge found -> $OllamaEntry" -ForegroundColor Green
}

# 4. Load & backup existing Antigravity mcp_config.json (never lose existing servers)
if (-not (Test-Path $ConfigDir)) {
  New-Item -ItemType Directory -Path $ConfigDir -Force | Out-Null
}

$ConfigObj = $null
if (Test-Path $ConfigPath) {
  $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
  $BackupPath = Join-Path $ConfigDir "mcp_config.backup.$Stamp.json"
  Copy-Item -Path $ConfigPath -Destination $BackupPath -Force
  Write-Host "[OK] Existing config backed up -> $BackupPath" -ForegroundColor Cyan
  $Raw = (Get-Content $ConfigPath -Raw).TrimStart([char]0xFEFF)
  if ($Raw -and $Raw.Trim()) {
    $ConfigObj = $Raw | ConvertFrom-Json
  }
}
if (-not $ConfigObj) {
  $ConfigObj = [PSCustomObject]@{ mcpServers = [PSCustomObject]@{} }
}
if (-not ($ConfigObj.PSObject.Properties.Name -contains "mcpServers")) {
  $ConfigObj | Add-Member -NotePropertyName "mcpServers" -NotePropertyValue ([PSCustomObject]@{})
}

function Set-McpEntry($Name, $Obj) {
  if ($ConfigObj.mcpServers.PSObject.Properties.Name -contains $Name) {
    $ConfigObj.mcpServers.$Name = $Obj
  } else {
    $ConfigObj.mcpServers | Add-Member -NotePropertyName $Name -NotePropertyValue $Obj
  }
}

# 5. Register verified Jarvis Pack MCP servers (using full executable paths for Windows Electron compatibility)
$UvxExe = if ($UvxCmd) { $UvxCmd } else { "uvx" }

# Eyes + Windows GUI Hands (CursorTouch/Windows-MCP)
$WindowsMcp = [PSCustomObject]@{
  command = $UvxExe
  args    = @("windows-mcp", "serve")
}
if (-not $UvxCmd) {
  $WindowsMcp | Add-Member -NotePropertyName "disabled" -NotePropertyValue $true
}
Set-McpEntry "windows-mcp" $WindowsMcp

# PC Terminal + File Hands (wonderwhy-er/DesktopCommanderMCP)
Set-McpEntry "desktop-commander" ([PSCustomObject]@{
  command = $NpxCmd
  args    = @("-y", "@wonderwhy-er/desktop-commander@latest")
})

# Browser Eyes + Hands (microsoft/playwright-mcp)
Set-McpEntry "playwright" ([PSCustomObject]@{
  command = $NpxCmd
  args    = @("-y", "@playwright/mcp@latest")
})

# Live Docs Eyes (upstash/context7)
Set-McpEntry "context7" ([PSCustomObject]@{
  command = $NpxCmd
  args    = @("-y", "@upstash/context7-mcp@latest")
})

# Persistent Long-Term Memory (@modelcontextprotocol/server-memory)
$MemoryFile = Join-Path $ConfigDir "jarvis-memory.jsonl"
Set-McpEntry "memory" ([PSCustomObject]@{
  command = $NpxCmd
  args    = @("-y", "@modelcontextprotocol/server-memory")
  env     = [PSCustomObject]@{
    MEMORY_FILE_PATH = $MemoryFile
  }
})

# Local Free AI (ollama-bridge)
Set-McpEntry "ollama-bridge" ([PSCustomObject]@{
  command = $NodeCmd
  args    = @($OllamaEntry)
  env     = [PSCustomObject]@{
    OLLAMA_URL = "http://127.0.0.1:11434"
  }
})

# Optional Voice Ears + Speech (mbailey/voicemode)
$VoiceEntry = [PSCustomObject]@{
  command = $UvxExe
  args    = @("--from", "voice-mode", "voicemode-mcp-launcher")
}
if (-not ($WithVoice -and $UvxCmd)) {
  $VoiceEntry | Add-Member -NotePropertyName "disabled" -NotePropertyValue $true
}
Set-McpEntry "voicemode" $VoiceEntry

# 6. Write BOM-free UTF-8 JSON
$Json = $ConfigObj | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($ConfigPath, $Json, (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "==============================================================" -ForegroundColor Green
Write-Host "  JARVIS PACK INSTALLED (ZERO ADMIN NEEDED)!" -ForegroundColor Green
Write-Host "==============================================================" -ForegroundColor Green
Write-Host "Config saved to: $ConfigPath" -ForegroundColor Cyan
Write-Host "Memory file:     $MemoryFile" -ForegroundColor Cyan
Write-Host ""
Write-Host "Active MCP Servers:" -ForegroundColor White
Write-Host "  [Eyes + GUI Hands]  windows-mcp       ($(if ($UvxCmd) { 'ENABLED' } else { 'DISABLED - install uv' }))" -ForegroundColor White
Write-Host "  [Terminal + Files]  desktop-commander (ENABLED)" -ForegroundColor White
Write-Host "  [Browser Control]   playwright        (ENABLED)" -ForegroundColor White
Write-Host "  [Live 2026 Docs]    context7          (ENABLED)" -ForegroundColor White
Write-Host "  [Long-Term Memory]  memory            (ENABLED)" -ForegroundColor White
Write-Host "  [Local Ollama AI]   ollama-bridge     (ENABLED)" -ForegroundColor White
Write-Host "  [Voice Talk/Listen] voicemode         ($(if ($WithVoice -and $UvxCmd) { 'ENABLED' } else { 'DISABLED - re-run with -WithVoice' }))" -ForegroundColor Gray
Write-Host ""
Write-Host "Next step: Apna Antigravity Desktop App / IDE / agy CLI restart karein aur New Chat start karein!" -ForegroundColor Yellow
