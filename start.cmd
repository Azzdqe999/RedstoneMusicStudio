@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONHOME="
set "JAVA_TOOL_OPTIONS="
set "_JAVA_OPTIONS="
set "JDK_JAVA_OPTIONS="
set "NODE_OPTIONS="
set "QT_PLUGIN_PATH="
set "QT_QPA_PLATFORM_PLUGIN_PATH="
set "BIN=runtime\Python"
if not exist "runtime\ready-1.1" (
  echo Preparing local runtime for first use. Internet required.
  if not exist "runtime\python-ready" powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;New-Item -ItemType Directory -Force -Path var/downloads | Out-Null;$p='var/downloads/python';if (!(Test-Path $p)) {Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip' -OutFile $p};if ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes((Resolve-Path $p).Path))).Replace('-','') -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') {throw 'Invalid Python archive. Remove var/downloads/python and retry.'};Add-Type -AssemblyName System.IO.Compression.FileSystem;[IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path $p).Path,(Join-Path $pwd 'runtime/Python'));[IO.File]::WriteAllText((Join-Path $pwd 'runtime/python-ready'),'ok')"
  if errorlevel 1 goto fail
  "%BIN%\python.exe" install_runtime.py
  if errorlevel 1 goto fail
)
start "" "%BIN%\pythonw.exe" "%~dp0launch.py" %*
exit /b
:fail
echo Setup failed. Check your network and available space, then retry.
pause
exit /b 1
