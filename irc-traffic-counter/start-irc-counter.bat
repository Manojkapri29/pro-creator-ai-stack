@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-irc-counter.ps1" %*
if errorlevel 1 (
  echo.
  echo IRC Traffic Survey Counter stopped with an error. Press any key to close...
  pause >nul
)
