@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-remote-bridge.ps1"
if errorlevel 1 (
  echo.
  echo Bridge exited with an error. Press any key to close...
  pause >nul
)
