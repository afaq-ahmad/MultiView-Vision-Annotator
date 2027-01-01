# Windows installer packaging

This directory builds the offline Windows x64 installer for MultiView Vision
Annotator 0.4.0. It is separate from the inherited upstream FrameInsight
installer. The original FrameInsight MIT copyright is retained.

Prerequisites on a Linux packaging machine: Python 3.12 environment with the
project requirements, compiled frontend/dist, curl, MinGW-w64 x86-64 GCC and
windres, NSIS 3.11 or compatible. The build uses official pinned Windows
dependency wheels and CPython's embeddable distribution, so no PyInstaller
cross-compilation is needed. Use trusted signed distribution packages for
the build tools. The CPython archive is verified against the published
SHA-256; wheel package names, platform tags and internal RECORD hashes are
checked. The build is network-enabled but the installed application works
offline. From the repository root run:

    MVA_SOURCE_COMMIT=$(git rev-parse HEAD) MVA_SOURCE_TREE=/absolute/path/source-tree.json bash packaging/mva-offline-windows-v0.4.0/build.sh

On Debian's relocated compiler setup, set CC=x86_64-w64-mingw32-gcc-14-posix
and NSISDIR to the installed NSIS resources when necessary. Delete the
Windows wheel cache before changing pinned dependencies. The build outputs
an unsigned EXE in .pitchstudio-build/windows/output. Review/sign it under
your organization's procedures; verify the payload by extracting with 7-Zip
and comparing all staged file hashes against build-manifest.json. A Windows
workstation must run the installation and runtime smoke test before rollout.
Do not run the installer as administrator.

The native tray launcher starts the private pythonw.exe process, opens the
loopback browser editor after server readiness, and stops the server when
the tray exits. It uses a legacy-compatible mutex and named events; no
updater or inference startup. The installer creates shortcuts, registers
uninstall and leaves the per-user data directory separate. All shipped
application source is under app/source.

The Windows multimedia dependency is PyAV 18.1.1 (FFmpeg vendor 8.1.3-1). The prior 18.1.0 wheel was yanked for memory corruption; do not put it in the Windows wheel cache. See the exact Windows wheel requirements and source catalog.

Create the source inventory from a clean checkout of the exact release commit with the supplied `inventory.py` (or verify all blobs against GitHub tree metadata). The inventory uses SHA-256 Git-style blob hashes regardless of the repository hash algorithm. Do not include local data, environments or generated build trees. Set MVA_OFFLINE_CACHE=1 to reuse independently verified cached wheels. The current recipe uses packaging/mva-windows/windows_server.py for graceful editor shutdown.
