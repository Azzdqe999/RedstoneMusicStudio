@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "BIN=.venv\Scripts"
if exist runtime\Python\pythonw.exe set "BIN=runtime\Python"
if not exist "%BIN%\pythonw.exe" (
  echo Run setup.cmd first.
  pause
  exit /b 1
)
start "" "%BIN%\pythonw.exe" "%~dp0launch.py" %*
