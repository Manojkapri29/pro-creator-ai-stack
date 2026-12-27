@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-jarvis-remote.ps1" %*
if errorlevel 1 (
  echo.
  echo Jarvis Remote Bridge stopped with an error. Press any key to close...
  pause >nul
)
