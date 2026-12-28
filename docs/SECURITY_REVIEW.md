# Security review — PitchStudio Annotator 0.1.0

Date: 27 December 2026. Scope: quick static review of the checked-out FrameInsight source at revision `0614a5ef36469025cc5b5df4953a93935f351986`, dependency advisories, local installation and new sports annotation paths. Not a formal penetration test, malware scan or security certification.

## Findings, mitigation, residual risk

| Area | Finding and action |
|---|---|
| License/source | MIT license verified at upstream revision; git integrity check passed, no repository symlinks found. Original copyright retained. |
| Network/update/install | Upstream contains network release checking, download, and installer handoff (including Windows PowerShell). These represent legitimate but unnecessary code-execution risk for this workflow. Removed updater startup and HTTP routes, update UI, and automatic desktop release workflow. Inactive upstream source/tests remain for attribution/development history; do not execute legacy installers. |
| Inference | Upstream detector loads serialized model weights, which can be unsafe when obtained from untrusted sources. Proposal-job execution returns HTTP 403 in this build; setup excludes GPU/ML weights and optional GPU dependencies. No models supplied. |
| Local API | Loopback-only supported launch. Host/origin checks and WebSocket host/origin protection. No public deployment or authentication. A process/user on the same machine may access the local app. |
| Import | Strict versioned JSON validation, duplicate key rejection, finite numbers, valid bounds, unique camera IDs and local observations, source ledger checks, explicit video mapping, size/count caps. Atomic revision-checked import refuses existing annotations. No executable fields or model deserialization. Upload transport is still local; resource exhaustion is possible for large untrusted inputs. |
| Paths/backup | Inherited restore and deletion code reviewed for path/archive handling; no exploit established in this limited review. Local video path selection intentionally permits local video files. Use trusted source media and backups only. |
| npm | Initial audit: 21 advisories (12 moderate, 7 high, 2 critical). Updated bundler/test tools and removed unused shadcn CLI dependency; vendored its required MIT CSS with license. Reinstalled audited lockfile: zero known npm vulnerabilities reported by npm audit at review time. |
| Python | Initial pip-audit flagged Pillow 11.3.0 and pytest 8.3.4. Updated to Pillow 13.0.0 and pytest 9.0.3. Re-audit found one advisory with no available fix: CVE-2026-137940, ImageMath signed integer division/modulo crash with crafted mode-I images. No ImageMath use found in this app's Python source; no untrusted TIFF processing is part of the normal video workflow. Still a residual dependency risk. Check new releases before deployment. |
| Media | Native FFmpeg/PyAV decoding and image libraries process complex formats. Malformed media can cause crashes or other vulnerabilities; use trusted recordings, keep OS/dependencies patched, and do not use administrative/root privileges. |
| Data | No team data, private JSON, original videos, cache, credentials or venv embedded in distribution. App stores local SQLite and frame data; backups and exports are private files that must be protected. |

No evidence of malicious behavior identified in the reviewed paths; this does not establish that every line, dependency, packaged binary or future update is safe. The supplied distribution is source plus built frontend, not a signed executable. Review the changes and dependencies, run in an unprivileged user environment, and perform organizational security review before broad deployment.

## Reproduce dependency checks

```bash
cd frontend && npm ci --ignore-scripts && npm audit
cd ..
python -m pip install pip-audit
python -m pip_audit --path .venv/lib/python3.12/site-packages
```

Use the equivalent Windows environment path (`.venv/Lib/site-packages`) on Windows. Audit requires network access; findings change over time. Do not install an audit tool on a production workstation solely to use the app.


## Update for 0.2.0 (28 December 2026)

Added source hash verification and an explicit confirmation gate for restoring reviewed-frame state. Bulk deletion previews the exact camera/IDs/observation count, rejects stale or invalid selections, and preserves undo through the existing revision-checked editor. Added websockets 17.4 for the local WebSocket transport and a local-only desktop launcher. Re-audit of Python application plus build environment found only the already noted Pillow CVE without a fix. The PyInstaller recipe was tested as a frozen Linux application; no Windows executable is supplied. Windows builds are unsigned until independently built, reviewed and approved by your team. Do not install or execute upstream release scripts or use administrator privileges.
