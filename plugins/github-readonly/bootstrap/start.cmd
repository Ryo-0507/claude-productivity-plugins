@echo off
setlocal

for /f "usebackq tokens=1-3" %%a in ("%~dp0assets.txt") do (
  if "%%a"=="Windows-%PROCESSOR_ARCHITECTURE%" set "asset_url=%%b" & set "asset_sha256=%%c"
)
if not defined asset_url (
  echo Unsupported platform: %PROCESSOR_ARCHITECTURE% >&2
  exit /b 1
)

set "server=%CLAUDE_PLUGIN_DATA%\%asset_sha256%.exe"
set "PSModulePath="
if not exist "%server%" powershell -NoProfile -Command ^
  "$ErrorActionPreference = 'Stop';" ^
  "$env:Path = $env:SystemRoot + '\System32';" ^
  "$workDir = Join-Path $env:CLAUDE_PLUGIN_DATA (New-Guid);" ^
  "New-Item -ItemType Directory $workDir | Out-Null;" ^
  "Push-Location $workDir;" ^
  "try {" ^
  "  curl.exe -fsSLo archive.zip --ssl-revoke-best-effort $env:asset_url;" ^
  "  if ((Get-FileHash archive.zip).Hash -ne $env:asset_sha256) { throw 'Hash mismatch: ' + $env:asset_url };" ^
  "  tar.exe -xf archive.zip github-mcp-server.exe;" ^
  "  Move-Item github-mcp-server.exe $env:server -ErrorAction SilentlyContinue;" ^
  "} finally {" ^
  "  Pop-Location;" ^
  "  Remove-Item -Recurse -Force $workDir;" ^
  "}" < nul >&2
"%server%" %*
