# Run only on a disposable Windows build/test machine. Never uninstall a user's existing install.
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $env:GITHUB_ACTIONS -ne 'true') { throw 'Run this test on an isolated GitHub-hosted Windows runner.' }
Set-Location (Join-Path $PSScriptRoot '..')
$setup = (Resolve-Path 'deliverables/windows/MVA_v0.3.0_Windows_x64_Setup.exe').Path
$installDir = Join-Path $env:LOCALAPPDATA 'Programs\MultiView Vision Annotator'
$legacyData = Join-Path $env:LOCALAPPDATA 'PitchStudio Annotator\Data'
if (Test-Path $installDir) { throw 'Existing application found; refusing to overwrite in installer test.' }
if (Test-Path $legacyData) { throw 'Existing data found; refusing to touch it on this test machine.' }
New-Item -ItemType Directory -Path $legacyData -Force | Out-Null
$sentinel = Join-Path $legacyData 'mva-installer-preserve-test.txt'
Set-Content -Path $sentinel -Value 'must survive install and uninstall'
$server = $null
try {
    $p = Start-Process -FilePath $setup -ArgumentList '/S' -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Installer exited $($p.ExitCode)" }
    $exe = Join-Path $installDir 'MultiViewVisionAnnotator.exe'
    if (!(Test-Path $exe)) { throw 'Installed launcher missing' }
    $bytes = [System.IO.File]::ReadAllBytes($exe)
    $pe = [BitConverter]::ToInt32($bytes, 0x3c)
    if ([BitConverter]::ToUInt16($bytes,$pe+4) -ne 0x8664) { throw 'Application executable is not x64' }
    Remove-Item Env:PITCHSTUDIO_DATA -ErrorAction SilentlyContinue
    & $exe --self-test
    if ($LASTEXITCODE -ne 0) { throw 'Installed runtime self-test failed' }
    if (!(Test-Path (Join-Path $legacyData 'projects.sqlite3'))) { throw 'Legacy data location not used' }
    $server = Start-Process -FilePath $exe -ArgumentList '--no-browser' -PassThru
    $ready = $false
    for ($attempt=0; $attempt -lt 90; $attempt++) {
        if ($server.HasExited) { throw "Installed server exited $($server.ExitCode)" }
        try {
            $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8765/' -TimeoutSec 3
            if ($r.StatusCode -eq 200 -and $r.Content -match 'MultiView Vision Annotator') {
                Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/projects' -TimeoutSec 3 | Out-Null
                $ready = $true
                break
            }
        } catch { Start-Sleep -Seconds 1 }
        Start-Sleep -Seconds 1
    }
    if (!$ready) { throw 'Installed frontend or API did not respond' }
    Write-Host 'Windows installed executable, database, frontend and local API OK.'
} finally {
    # Stop only the test process (and its children) before uninstalling.
    if ($server -and !$server.HasExited) {
        taskkill /PID $server.Id /T /F | Out-Null
        Start-Sleep -Seconds 2
    }
    $uninstall = Join-Path $installDir 'Uninstall.exe'
    if (Test-Path $uninstall) {
        $p = Start-Process -FilePath $uninstall -ArgumentList '/S' -Wait -PassThru
        if ($p.ExitCode -ne 0) { throw "Uninstall exited $($p.ExitCode)" }
        Start-Sleep -Seconds 2
        if (Test-Path (Join-Path $installDir 'MultiViewVisionAnnotator.exe')) { throw 'Uninstall did not remove the application' }
    }
    if (!(Test-Path $sentinel)) { throw 'Uninstall removed project data' }
}
Write-Host 'Windows installer and data-preserving uninstaller smoke test passed.'
