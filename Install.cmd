@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONOPTIMIZE=0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PY=python"
where python.exe >nul 2>nul || set "PY=py -3.11"
%PY% -c "import sys; sys.exit(sys.version_info < (3,11))" 2>nul
if errorlevel 1 (
  echo Install Python 3.11 x64 with Tk and add python.exe to PATH.
  pause
  exit /b 1
)
%PY% -B scripts\Release.py %*
set "rc=%ERRORLEVEL%"
pause
exit /b %rc%
