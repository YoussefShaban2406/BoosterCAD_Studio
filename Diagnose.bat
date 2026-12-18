@echo off
call "%~dp0_env.bat" || exit /b 1
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\diagnose_env.py
pause
