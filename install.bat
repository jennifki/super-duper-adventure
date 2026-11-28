@echo off
rem Data Analysis module: environment setup. Double-click this file.
rem All text output is produced by setup\install.ps1 (UTF-8).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\install.ps1" %*
echo.
pause
