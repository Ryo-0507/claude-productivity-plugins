$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$platform = "Windows-$env:PROCESSOR_ARCHITECTURE"
$line = Get-Content "$PSScriptRoot\assets.txt" | Where-Object { $_.StartsWith("$platform ") }
if (-not $line) { [Console]::Error.WriteLine("Unsupported platform: $platform"); exit 1 }
$null, $url, $sha256, $executable = $line.Split(' ')
$installDir = Join-Path $env:CLAUDE_PLUGIN_DATA $sha256
if (-not (Test-Path $installDir)) {
    $workDir = Join-Path $env:CLAUDE_PLUGIN_DATA "download-$([guid]::NewGuid())"
    $filesDir = Join-Path $workDir 'files'
    New-Item -ItemType Directory -Force $filesDir | Out-Null
    try {
        $archive = Join-Path $workDir 'archive.zip'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
        if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $sha256) { throw "Hash mismatch: $url" }
        & "$env:SystemRoot\System32\tar.exe" -xf $archive -C $filesDir $executable
        if ($LASTEXITCODE -ne 0) { throw "Failed to extract: $url" }
        try { Move-Item $filesDir $installDir } catch { if (-not (Test-Path $installDir)) { throw } }
    } catch {
        [Console]::Error.WriteLine($_)
        exit 1
    } finally {
        Remove-Item -Recurse -Force $workDir -ErrorAction SilentlyContinue
    }
}
