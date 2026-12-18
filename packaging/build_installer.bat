@echo off
rem Developer build: BoosterCAD.exe (PyInstaller) + Windows installer (Inno Setup 6).
rem   PYTHON  - python.exe of a venv with requirements.txt + pyinstaller (default: ..\.venv\Scripts\python.exe)
rem   ISCC    - Inno Setup compiler (default: per-user or Program Files install of Inno Setup 6)
rem Output: build\dist\BoosterCAD\BoosterCAD.exe and build\installer\BoosterCAD_Studio_Setup_<version>.exe
setlocal
cd /d "%~dp0.."
if "%PYTHON%"=="" set "PYTHON=%CD%\.venv\Scripts\python.exe"
if "%ISCC%"=="" if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%PYTHON%" (echo Python not found: %PYTHON% & exit /b 1)
"%PYTHON%" -m PyInstaller --version >nul 2>&1 || "%PYTHON%" -m pip install pyinstaller==6.22.3 || exit /b 1
"%PYTHON%" -m PyInstaller --noconfirm --clean --workpath build\work --distpath build\dist packaging\boostercad.spec || exit /b 1
if "%ISCC%"=="" (echo Inno Setup 6 not found: only build\dist\BoosterCAD was made. & exit /b 1)
"%ISCC%" packaging\boostercad.iss || exit /b 1
echo Done: build\installer
