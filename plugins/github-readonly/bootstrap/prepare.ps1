param($Url, $Sha256, $Executable, $Server)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'

$workDir = "$env:CLAUDE_PLUGIN_DATA\download-$(New-Guid)"
New-Item -ItemType Directory $workDir | Out-Null
Push-Location $workDir

try {
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile archive.zip
    if ((Get-FileHash archive.zip -Algorithm SHA256).Hash -ne $Sha256) { throw "Hash mismatch: $Url" }
    & "$env:SystemRoot\System32\tar.exe" -xf archive.zip $Executable
    Move-Item $Executable $Server -ErrorAction SilentlyContinue
    if (-not (Test-Path $Server)) { throw "Failed to install: $Server" }
} finally {
    Pop-Location
    Remove-Item -Recurse -Force $workDir
}
