param([switch]$RebuildFrontend)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Check-Exit([string]$Label) { if($LASTEXITCODE -ne 0) { throw "$Label failed (exit $LASTEXITCODE)" } }
if (!(Test-Path '.venv\Scripts\python.exe')) {
    & py -3.12 -m venv .venv
    Check-Exit 'Create Python 3.12 environment'
}
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
Check-Exit 'Install Python dependencies'
if ($RebuildFrontend -or !(Test-Path 'frontend\dist\index.html')) {
    if (!(Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw 'Install Node.js LTS (includes npm), reopen PowerShell and rerun setup.' }
    & node --version
    Check-Exit 'Node version check'
    & npm.cmd --version
    Check-Exit 'npm version check'
    Push-Location frontend
    try {
        & npm.cmd ci --ignore-scripts --no-audit --no-fund
        Check-Exit 'Install frontend dependencies'
        & npm.cmd run build
        Check-Exit 'Build frontend'
    } finally { Pop-Location }
}
& .\.venv\Scripts\python.exe scripts/pitchstudio_desktop.py --self-test
Check-Exit 'Application self-test'
Write-Host 'Setup completed. Double-click Start-PitchStudio.cmd.'
