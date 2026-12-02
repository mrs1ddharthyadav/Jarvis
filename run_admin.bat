@echo off
rem Starts WinAssistent with administrator rights (asks Windows for permission once).
cd /d "%~dp0"

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Asking Windows for administrator rights...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -WorkingDirectory '%~dp0' -Verb RunAs"
    exit /b
)

title WinAssistent (Administrator)
set FOR_DISABLE_CONSOLE_CTRL_HANDLER=1
".venv\Scripts\python.exe" -m assistant %*
echo.
echo Assistant stopped. Press any key to close this window.
pause >nul
