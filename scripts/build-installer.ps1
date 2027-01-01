param([switch]$RebuildFrontend)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
& (Join-Path $PSScriptRoot 'build-windows.ps1') -RebuildFrontend:$RebuildFrontend
$nsis = Get-Command makensis.exe -ErrorAction SilentlyContinue
if (!$nsis) { throw 'Install NSIS 3.x and add makensis.exe to PATH.' }
Push-Location packaging/mva-windows
try { & $nsis.Source /V3 installer.nsi; if ($LASTEXITCODE -ne 0) { throw "NSIS failed: $LASTEXITCODE" } }
finally { Pop-Location }
Get-FileHash deliverables/windows/MVA_v0.4.0_Windows_x64_Setup.exe -Algorithm SHA256
