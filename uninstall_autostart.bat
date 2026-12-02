@echo off
rem Stops WinAssistent from starting automatically at sign-in.
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
schtasks /Delete /TN "WinAssistent" /F
echo.
pause
