@echo off
setlocal
set "executable="
for /f "usebackq tokens=1-4" %%a in ("%~dp0assets.txt") do if "%%a"=="Windows-%PROCESSOR_ARCHITECTURE%" set "executable=%CLAUDE_PLUGIN_DATA%\%%c\%%d"
if not defined executable (
  echo Unsupported platform: %PROCESSOR_ARCHITECTURE% >&2
  exit /b 1
)
rem Windows PowerShell cannot load its own modules with the path inherited from PowerShell 7
set "PSModulePath="
if not exist "%executable%" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0prepare.ps1" < nul || exit /b 1
"%executable%" %*
