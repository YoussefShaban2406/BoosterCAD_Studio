@echo off
cd /d "%~dp0"
echo Updating the Microsoft Visual C++ runtime ^(required by Qt^). Allow the administrator prompt if it appears...
powershell -NoProfile -Command "try { Invoke-WebRequest -Uri 'https://aka.ms/vs/17/release/vc_redist.x64.exe' -OutFile ($env:TEMP + '\vc_redist.x64.exe') -UseBasicParsing; Start-Process \"$env:TEMP\vc_redist.x64.exe\" -ArgumentList '/install','/quiet','/norestart' -Wait -Verb RunAs } catch { Write-Host $_ }"
echo Reinstalling PySide6...
".venv\Scripts\python.exe" -m pip install --force-reinstall --no-cache-dir PySide6
exit /b 0
