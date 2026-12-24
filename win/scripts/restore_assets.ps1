# Restore the icon PNG from gzip+base64 text parts.
# Run once after cloning the repo, before packaging:
#   powershell -ExecutionPolicy Bypass -File scripts\restore_assets.ps1
$ErrorActionPreference = 'Stop'

$skillRoot = Split-Path -Parent $PSScriptRoot
$partsDir = Join-Path $skillRoot 'assets\icon\parts'
$dst = Join-Path $skillRoot 'assets\app\app\assets\icon.png'

$parts = Get-ChildItem -Path $partsDir -Filter 'part_*.txt' | Sort-Object Name
if (-not $parts) {
  Write-Error "Icon parts not found: $partsDir"
  exit 1
}

$b64 = -join ($parts | ForEach-Object {
  ([IO.File]::ReadAllText($_.FullName) -replace '\s+', '')
})
$compressed = [Convert]::FromBase64String($b64)

$msIn = New-Object IO.MemoryStream(,$compressed)
$gz = New-Object IO.Compression.GzipStream($msIn, [IO.Compression.CompressionMode]::Decompress)
$msOut = New-Object IO.MemoryStream
$gz.CopyTo($msOut)
$gz.Close()
$data = $msOut.ToArray()

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
[IO.File]::WriteAllBytes($dst, $data)
Write-Host ("Restored: {0} ({1} bytes)" -f $dst, $data.Length)
