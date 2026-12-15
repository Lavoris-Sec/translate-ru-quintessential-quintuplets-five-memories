@echo off
setlocal
cd /d "%~dp0"
echo Goto02 local package tool. The game will not start.
python "%~dp0scripts\Apply-Goto02Release.py"
set "qqexit=%ERRORLEVEL%"
pause
exit /b %qqexit%
