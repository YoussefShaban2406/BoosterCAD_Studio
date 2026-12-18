@echo off
setlocal enabledelayedexpansion
call "%~dp0_env.bat" || exit /b 1
cd /d "%~dp0"
set FILES=
for %%f in (pumps\*.stp pumps\*.step *.stp *.step) do set FILES=!FILES! "%%f"
".venv\Scripts\python.exe" scripts\selftest.py !FILES!
echo.
echo Results saved in selftest_report.txt
pause
