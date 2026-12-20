@echo off
cd /d "%~dp0" || exit /b 1
python -X utf8 -B updates/Prepare.py --interactive
set "rc=%errorlevel%"
pause
exit /b %rc%
