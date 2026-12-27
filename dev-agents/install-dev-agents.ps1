# Zero-Admin Global Installer for Antigravity Software Development Agents (Windows)
# Installs all 8 custom software dev agents into %USERPROFILE%\.gemini\config\agents\
# so they are available across EVERY project in Antigravity App, IDE, and agy CLI.
# Requires NO Administrator ID/password and NO UAC prompt.
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$TargetDir = Join-Path $env:USERPROFILE ".gemini\config\agents"
$RawBase = "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/.agents/agents"
$Agents = @(
  "dev-lead.md",
  "software-architect.md",
  "frontend-engineer.md",
  "backend-engineer.md",
  "debugger-pro.md",
  "qa-test-engineer.md",
  "code-security-reviewer.md",
  "devops-deployer.md"
)

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  Antigravity Software Development Agents - Global Installer" -ForegroundColor Cyan
Write-Host "  Zero-Admin | Installs 8 Specialist Dev Agents for ALL Projects" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $TargetDir)) {
  New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LocalAgentsDir = Join-Path (Split-Path -Parent $ScriptDir) ".agents\agents"

foreach ($file in $Agents) {
  $Dest = Join-Path $TargetDir $file
  $LocalSrc = Join-Path $LocalAgentsDir $file
  if (Test-Path $LocalSrc) {
    Copy-Item -Path $LocalSrc -Destination $Dest -Force
    Write-Host "[OK] Installed (local)  -> $file" -ForegroundColor Green
  } else {
    Invoke-WebRequest -Uri "$RawBase/$file" -UseBasicParsing -OutFile $Dest
    Write-Host "[OK] Installed (GitHub) -> $file" -ForegroundColor Green
  }
}

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  ALL 8 SOFTWARE DEV AGENTS INSTALLED!" -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "Location: $TargetDir" -ForegroundColor Cyan
Write-Host ""
Write-Host "Installed Agents:" -ForegroundColor White
Write-Host "  1. dev-lead               (Lead & Multi-Agent Orchestrator - Main/Subagent)" -ForegroundColor White
Write-Host "  2. software-architect     (System Design, API & DB Specs - Main/Subagent)" -ForegroundColor White
Write-Host "  3. frontend-engineer      (React, Next.js, Tailwind, UI/UX, A11y)" -ForegroundColor White
Write-Host "  4. backend-engineer       (Node, FastAPI, SQL/Firestore, Auth, APIs)" -ForegroundColor White
Write-Host "  5. debugger-pro           (Root-Cause Tracing & Regression Fixes)" -ForegroundColor White
Write-Host "  6. qa-test-engineer       (TDD, Pytest/Vitest/Playwright, Verification)" -ForegroundColor White
Write-Host "  7. code-security-reviewer (Read-Only Diff, Bug & Security Auditor)" -ForegroundColor White
Write-Host "  8. devops-deployer        (Docker, GitHub Actions, Cloud Run, CI/CD)" -ForegroundColor White
Write-Host ""
Write-Host "Next step: Open a New Chat in Antigravity App / IDE / agy CLI (or run /agents)." -ForegroundColor Yellow
