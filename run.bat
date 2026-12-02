@echo off
cd /d "%~dp0"
set FOR_DISABLE_CONSOLE_CTRL_HANDLER=1
".venv\Scripts\python.exe" -m assistant %*
