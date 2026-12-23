@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
py -3.12 -m venv .venv || goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
call start.cmd
exit /b
:fail
echo Install Python 3.12 x64 with the Windows launcher and check your connection.
pause
exit /b 1
