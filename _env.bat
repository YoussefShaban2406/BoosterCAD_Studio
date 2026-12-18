@echo off
REM Shared: builds .venv on a standard python.org Python 3.12 (conda Pythons conflict with Qt).
cd /d "%~dp0"
if exist ".venv\.deps_ok_py312" (
  ".venv\Scripts\python.exe" -c "import reportlab, ezdxf" >nul 2>&1
  if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install reportlab ezdxf || goto :fail
  )
  exit /b 0
)
set "PY312=%LocalAppData%\Programs\Python\Python312\python.exe"
if not exist "%PY312%" (
  echo Installing Python 3.12 for BoosterCAD only. Your current Python is left untouched.
  powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe' -OutFile ($env:TEMP + '\py312.exe') -UseBasicParsing"
  if exist "%TEMP%\py312.exe" start /wait "" "%TEMP%\py312.exe" /quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_test=0 Shortcuts=0
)
if not exist "%PY312%" (
  echo Could not install Python 3.12 automatically. Install Python 3.12 from python.org then run this again.
  pause & exit /b 1
)
if exist ".venv" rmdir /s /q ".venv"
"%PY312%" -m venv .venv
echo Installing dependencies. This can take several minutes...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install cadquery numpy scipy pytest reportlab ezdxf || goto :fail
".venv\Scripts\python.exe" -m pip install PySide6 vtk || goto :fail
echo ok> ".venv\.deps_ok_py312"
exit /b 0
:fail
echo.
echo Dependency install FAILED. Copy the messages above and send them.
pause
exit /b 1
