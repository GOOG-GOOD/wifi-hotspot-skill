# Build the Windows portable Electron app.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\build.ps1
$ErrorActionPreference = 'Stop'

$skillRoot = Split-Path -Parent $PSScriptRoot
$appDir = Join-Path $skillRoot 'assets\app'

if (-not (Test-Path (Join-Path $appDir 'package.json'))) {
  Write-Error "package.json not found under $appDir"
  exit 1
}

Push-Location $appDir
try {
  Write-Host "[1/3] restore icon assets"
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $skillRoot 'scripts\restore_assets.ps1')
  if ($LASTEXITCODE -ne 0) { Write-Error "restore_assets failed"; exit $LASTEXITCODE }

  Write-Host "[2/3] npm install"
  npm install
  if ($LASTEXITCODE -ne 0) { Write-Error "npm install failed"; exit $LASTEXITCODE }

  Write-Host "[3/3] electron-builder (win --dir)"
  npm run build
  if ($LASTEXITCODE -ne 0) { Write-Error "electron-builder failed"; exit $LASTEXITCODE }

  $out = Join-Path $appDir 'dist\win-unpacked'
  if (Test-Path $out) {
    Write-Host "Done. Portable output: $out"
  } else {
    Write-Warning "Expected output directory not found: $out"
  }
}
finally {
  Pop-Location
}
