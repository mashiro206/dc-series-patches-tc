@echo off
chcp 65001 >nul
setlocal
set "SCRIPT_DIR=%~dp0"

where powershell >nul 2>nul
if %errorlevel%==0 (
    set "PS_CMD=powershell"
) else (
    set "PS_CMD=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
)

"%PS_CMD%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%apply_patch.ps1" %*
set "EXIT_CODE=%errorlevel%"
if "%~1"=="" pause
exit /b %EXIT_CODE%
