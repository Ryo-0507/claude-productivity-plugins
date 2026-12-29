@echo off
setlocal

for /f "usebackq tokens=1-4" %%a in ("%~dp0assets.txt") do (
  if "%%a"=="Windows-%PROCESSOR_ARCHITECTURE%" (
    set "asset_url=%%b"
    set "asset_sha256=%%c"
    set "asset_executable=%%d"
  )
)
if not defined asset_url (
  echo Unsupported platform: %PROCESSOR_ARCHITECTURE% >&2
  exit /b 1
)

set "server=%CLAUDE_PLUGIN_DATA%\%asset_sha256%.exe"
set "PSModulePath="
if not exist "%server%" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0prepare.ps1" "%asset_url%" "%asset_sha256%" "%asset_executable%" "%server%" < nul >&2 || exit /b 1
)
"%server%" %*
