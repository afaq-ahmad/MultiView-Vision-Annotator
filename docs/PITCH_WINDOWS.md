# MultiView Vision Annotator 0.3.0 — Windows setup and executable build

## Recommended: standalone Windows setup

The v0.3.0 offline installer is `MultiView_Vision_Annotator_v0.3.0_Windows_x64_Setup.exe`. Obtain it from [GitHub Releases](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/releases) when published. It includes its own Windows x64 Python 3.13.17, PyAV 18.1.1 and compiled frontend, and requires no separate Python/npm install. Verify the [SHA-256 checksum and release notes](releases/mva-v0.3.0.md), back up existing projects and exit the old app before installing. Launch via the Start menu or desktop shortcut. The notification-area icon can open the editor, show the data folder, or exit. The unsigned package must be approved under your Windows/IT policy; never bypass a warning blindly. Uninstall leaves your project data intact.

For developers and custom builds, there are two additional ways to use this application:

- **Annotator/developer from source ZIP**: install Python once, run the provided setup. The release ZIP already contains the built React frontend. **Node/npm are not required** unless you modify frontend code or need to rebuild missing assets.
- **Team distribution from EXE**: one developer builds the complete Windows application folder. Colleagues then run the executable without installing Python, Node.js, npm or development packages.

This document describes the supported MVA build, not FrameInsight's older installer. Do not run the inherited upstream packaging scripts.

## 1. Source ZIP: Python-first installation

1. Install **64-bit Python 3.12** using the official Windows installer at https://www.python.org/downloads/windows/. Include the Python launcher (py).
2. Extract the ZIP to a local writable folder, e.g. `C:\MultiView_Vision_Annotator`. Do not run directly from inside ZIP or store the live database on a network share. Open PowerShell in the extracted folder.
3. Verify Python and install backend dependencies:

```powershell
py -3.12 --version
.\scripts\setup.ps1
```

The setup creates a separate `.venv`, installs wheel-only dependencies, checks built frontend assets, and runs a self-test. It does not install models or automatic updates. If your organization's PowerShell policy blocks scripts, use the manual commands below or ask IT to approve the inspected scripts; do not disable execution policy globally.

Manual equivalent (no Node needed when the supplied frontend/dist exists):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe scripts\pitchstudio_desktop.py --self-test
.\.venv\Scripts\python.exe scripts\pitchstudio_desktop.py
```

Or double-click **Start-MVA.cmd** after setup. The browser opens http://127.0.0.1:8765 when the loopback server is ready. Leave the console open; export/save before Ctrl+C. Source mode stores data in `.pitchstudio` inside the extracted folder unless `PITCHSTUDIO_DATA` is set. To upgrade without losing work, keep a backup and point the new release at the prior data directory, or import the exported checkpoint into a new project.

## 2. What npm is and when you need it

Python implements the backend, video decoding, database and import/export. React/TypeScript implements the browser interface. npm installs/builds frontend dependencies; it is bundled with Node.js, not installed with pip. Node is a **build tool** here; the application uses static browser assets at runtime.

For frontend developers or rebuilding:

1. Download the Windows x64 **LTS** MSI from https://nodejs.org/en/download (Node.js official site; Node 22 or 24 LTS is appropriate).
2. Run the installer under your team's IT policy, keeping npm and PATH integration enabled.
3. Close and reopen PowerShell, then run:

```powershell
node --version
npm.cmd --version
where.exe node
where.exe npm
```

Use `npm.cmd` in PowerShell to avoid the npm.ps1 execution-policy issue. Do not install the npm package from Python's pip.

From the project root:

```powershell
.\scripts\setup.ps1 -RebuildFrontend
```

Equivalent manual build:

```powershell
cd frontend
npm.cmd ci --ignore-scripts --no-audit --no-fund
npm.cmd test
npm.cmd run build
cd ..
```

`npm ci` installs from the included lockfile. If a source or lockfile changes, rebuild before packaging. npm is not needed by the final executable or by an annotator using the prebuilt frontend.

## 3. Build a Windows executable for the team

Run on a **Windows x64 build machine** with Python 3.12 x64 installed. PyInstaller is platform-specific: a Linux build cannot produce a supported Windows EXE. See https://pyinstaller.org/en/stable/operating-mode.html for bundle behavior. The included script uses PyInstaller 6.22.3, in one-folder mode for easier debugging and dependable native PyAV DLL loading.

From an extracted, trusted source folder:

```powershell
.\scripts\build-windows.ps1
```

If developer changes require rebuilding TypeScript and React first:

```powershell
.\scripts\build-windows.ps1 -RebuildFrontend
```

The script installs the requirements and pinned PyInstaller, bundles the exact supplied application modules, native PyAV libraries, Uvicorn/WebSocket modules and static frontend, copies license/notice material, and runs the output EXE in self-test mode with an isolated data directory. It prints a SHA-256 checksum.

Expected output:

```text
deliverables/
  windows/
    MultiViewVisionAnnotator/
      MultiViewVisionAnnotator.exe
      _internal/
        frontend/dist/
        native libraries and Python runtime
      LICENSE
      README.md
      PITCH_WINDOWS.md
      THIRD-PARTY-NOTICES/
```

**Distribute the entire MultiViewVisionAnnotator directory**, normally zipped. Do not distribute only the EXE; it needs its accompanying files. On an annotator's machine, extract locally and double-click MultiViewVisionAnnotator.exe. No Python, npm, Node.js, compiler, Docker, GPU models or database service required. The console intentionally remains open for error diagnostics and graceful shutdown.

Data survives rebuilds/upgrades because a frozen build defaults to:

```text
%LOCALAPPDATA%\PitchStudio Annotator\Data
```

The workspace/models folders are separate under the same per-user location. To use a specific existing source-install database, close all instances before pointing `PITCHSTUDIO_DATA` to the existing data directory. Never copy a live database or concurrently open one database from two app instances.

Important: the Windows EXE build has to be performed and verified on Windows. The native PyInstaller script is a separate developer build route and is not the recipe for the already-tested offline setup. The packaging script is intentionally unsigned. Do not bypass SmartScreen or endpoint-management policies; have your team inspect, sign/approve, and verify a produced package. PyAV's bundled native libraries have additional third-party license obligations. The build includes dependency notices and upstream reference material; review licensing of the precise Windows wheel binaries and corresponding-source requirements before distribution outside your team.

## 4. Validate executable before giving it to annotators

- Run `MultiViewVisionAnnotator.exe --self-test` from PowerShell; check the version, frontend, PyAV, websockets and SQLite report.
- Run the EXE normally (or with `--no-browser` if you prefer to open localhost manually).
- Create a new project, index a short trusted local video, inspect a frame, import a portable event and export it again.
- Close/reopen and import the saved checkpoint in a fresh project with identical videos; check timestamps, cursor, IDs and deleted tracks.
- Confirm source hash matching and test actual 4K playback, storage and responsiveness.
- Keep the console open and use Ctrl+C only after saved status/export. The app binds only 127.0.0.1:8765; never expose externally.

## 5. Troubleshooting

- `py` missing: install Python Launcher from official Python installer, then reopen terminal.
- `npm`/node not found: install the official Node LTS MSI, restart PowerShell. Only necessary for frontend rebuild.
- Missing frontend: check `frontend/dist/index.html` exists or rebuild.
- Port 8765 in use: close the previous MVA process gracefully; do not run two instances on the same port/data.
- EXE has missing DLL/asset: verify entire folder was copied and run the self-test. Rebuild on Windows x64 with supported Python. Do not download random DLL files.
- Low disk: exact original frame caches can be large for 4K. Keep data on a local SSD; back up/export first, then use supported cache controls.
- **Full Windows setup EXE:** install NSIS 3.x, add `makensis.exe` to PATH, then run `.\scripts\build-installer.ps1 -RebuildFrontend`. It first builds and smoke-tests the one-folder application, then creates `deliverables/windows/MVA_v0.3.0_Windows_x64_Setup.exe` with the MVA logo, desktop/Start shortcuts and uninstaller. No administrator or Python/npm setup is needed on the target machine. This script needs native Windows verification; unsigned setup may require IT approval.
- Keep the existing legacy `%LOCALAPPDATA%\PitchStudio Annotator\Data` location for upgrade compatibility. Close the earlier app, back up its data, and avoid simultaneous use of the same database. The installer deletes only its application directory, not project data.


## 6. Historical offline installer build and verification

The exact distributed setup uses the archived [offline NSIS recipe](../packaging/mva-offline-windows/BUILD.md), not PyInstaller. See its [release metadata](releases/mva-v0.3.0-windows.json) for the exact tested payload source revision and manifest checksum. The archived recipe targets the earlier build commit; do not run it against current main without updating its pinned source inventory and re-validating the resulting package.
