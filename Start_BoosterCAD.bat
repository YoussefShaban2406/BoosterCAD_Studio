@echo off
call "%~dp0_env.bat" || exit /b 1
cd /d "%~dp0"
".venv\Scripts\python.exe" main.py > startup_log.txt 2>&1
if not errorlevel 1 goto :eof
findstr /i /c:"DLL load failed" startup_log.txt >nul
if errorlevel 1 goto :fail
call "%~dp0_repair.bat"
".venv\Scripts\python.exe" main.py > startup_log.txt 2>&1
if not errorlevel 1 goto :eof
:fail
echo.
echo BoosterCAD failed to start. Collecting diagnostics...
".venv\Scripts\python.exe" scripts\diagnose_env.py > nul 2>&1
echo ------ startup_log.txt ------
type startup_log.txt
echo -----------------------------
echo A full report was saved to diagnostic_report.txt - send that file.
pause
