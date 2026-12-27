# Zero-Admin Local Antigravity Configurator (Desktop App / IDE / CLI)
# Writes ONLY to %USERPROFILE%\.gemini\config\mcp_config.json - no Admin rights needed.
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ServerScript = Join-Path $Root "server\index.mjs"
$ConfigDir = Join-Path $env:USERPROFILE ".gemini\config"
$ConfigPath = Join-Path $ConfigDir "mcp_config.json"

if (-not (Test-Path $ConfigDir)) {
  New-Item -ItemType Directory -Path $ConfigDir -Force | Out-Null
}

$ConfigObj = $null
if (Test-Path $ConfigPath) {
  $Raw = Get-Content $ConfigPath -Raw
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

$Entry = [PSCustomObject]@{
  command = "node"
  args    = @($ServerScript)
  env     = [PSCustomObject]@{
    OLLAMA_URL = "http://127.0.0.1:11434"
  }
}

if ($ConfigObj.mcpServers.PSObject.Properties.Name -contains "ollama-bridge") {
  $ConfigObj.mcpServers."ollama-bridge" = $Entry
} else {
  $ConfigObj.mcpServers | Add-Member -NotePropertyName "ollama-bridge" -NotePropertyValue $Entry
}

$Json = $ConfigObj | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($ConfigPath, $Json, (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "[OK] ollama-bridge successfully configured (NO admin required)!" -ForegroundColor Green
Write-Host "Config file: $ConfigPath" -ForegroundColor Cyan
Write-Host "Server path: $ServerScript" -ForegroundColor Cyan
Write-Host ""
Write-Host "Ab local Antigravity App / IDE / CLI restart karein ya new conversation start karein." -ForegroundColor Yellow
