@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop-backend.ps1"
exit /b %ERRORLEVEL%
