param([switch]$RebuildFrontend)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if ($env:OS -ne 'Windows_NT') { throw 'Run this script on Windows x64, not Linux/WSL.' }
function Check-Exit([string]$Label) { if($LASTEXITCODE -ne 0) { throw "$Label failed (exit $LASTEXITCODE)" } }
& (Join-Path $PSScriptRoot 'setup.ps1') -RebuildFrontend:$RebuildFrontend
& .\.venv\Scripts\python.exe -c "import struct,sys; assert sys.platform=='win32' and struct.calcsize('P')==8, 'Windows x64 Python required'"
Check-Exit 'Check architecture'
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: 'pyinstaller==6.22.3'
Check-Exit 'Install PyInstaller'
# One-folder build: only distribute the entire directory, not the executable alone.
$frontend = Join-Path (Get-Location) "frontend\dist"
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --console --name MultiViewVisionAnnotator --icon assets/mva.ico --distpath deliverables/windows --workpath .pitchstudio-build/work --specpath .pitchstudio-build --paths (Get-Location).Path --add-data "${frontend}:frontend/dist" --collect-all av --collect-all ijson --collect-submodules uvicorn --collect-submodules websockets --exclude-module torch --exclude-module ultralytics scripts/pitchstudio_desktop.py
Check-Exit 'Build executable'
$folder = 'deliverables\windows\MultiViewVisionAnnotator'
Copy-Item LICENSE -Destination "$folder\LICENSE"
Copy-Item README.md -Destination "$folder\README.md"
Copy-Item docs/PITCH_WINDOWS.md -Destination "$folder\PITCH_WINDOWS.md"
# Preserve bundled frontend license and upstream attribution.
Copy-Item frontend/src/vendor/SHADCN-LICENSE.md -Destination "$folder\SHADCN-LICENSE.md"
Copy-Item docs/upstream/README.md -Destination "$folder\UPSTREAM-README.md"
# Retain dependency license metadata and notices installed in the Python env.
$notices = Join-Path $folder 'THIRD-PARTY-NOTICES'
New-Item -ItemType Directory -Force $notices | Out-Null
Get-ChildItem '.venv\Lib\site-packages' -Directory -Filter '*.dist-info' | ForEach-Object {
    $metadata = $_
    $target = Join-Path $notices $metadata.Name
    New-Item -ItemType Directory -Force $target | Out-Null
    Get-ChildItem $metadata.FullName -File | Where-Object { $_.Name -match '^(LICENSE|NOTICE|COPYING|METADATA)' } | Copy-Item -Destination $target
    if(Test-Path (Join-Path $metadata.FullName 'licenses')) { Copy-Item (Join-Path $metadata.FullName 'licenses') -Destination $target -Recurse -Force }
}
# Include existing upstream native decoder source/notice references; review obligations before external distribution.
Copy-Item packaging/third-party -Destination "$folder\UPSTREAM-THIRD-PARTY" -Recurse -Force
# Use an isolated temporary data directory during the built EXE smoke check.
$oldData=$env:PITCHSTUDIO_DATA
$env:PITCHSTUDIO_DATA=Join-Path (Get-Location) '.pitchstudio-build\selftest-data'
try { & "$folder\MultiViewVisionAnnotator.exe" --self-test; Check-Exit 'Packaged executable self-test' }
finally { $env:PITCHSTUDIO_DATA=$oldData }
Get-FileHash "$folder\MultiViewVisionAnnotator.exe" -Algorithm SHA256 | Format-List
Write-Host "Built $folder\MultiViewVisionAnnotator.exe. Share the entire $folder directory."
