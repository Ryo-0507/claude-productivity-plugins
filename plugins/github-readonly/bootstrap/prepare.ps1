param($Url, $Sha256, $Executable, $Server)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'

$workDir = "$env:CLAUDE_PLUGIN_DATA\download-$(New-Guid)"
$archive = "$workDir\archive.zip"
New-Item -ItemType Directory $workDir | Out-Null

try {
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $archive
    if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $Sha256) { throw "Hash mismatch: $Url" }
    & "$env:SystemRoot\System32\tar.exe" -xf $archive -C $workDir $Executable
    Move-Item "$workDir\$Executable" $Server -ErrorAction SilentlyContinue
    if (-not (Test-Path $Server)) { throw "Failed to install: $Server" }
} finally {
    Remove-Item -Recurse -Force $workDir
}
