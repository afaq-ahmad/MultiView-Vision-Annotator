# MultiView Vision Annotator v0.3.0 — Windows x64

The first standalone MVA public-distribution package is the **same installer the maintainer has reported working successfully on Windows**. Download the installer and accompanying verification assets from [GitHub Releases](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/releases).

## Installation

1. Download `MultiView_Vision_Annotator_v0.3.0_Windows_x64_Setup.exe` and `SHA256SUMS.txt`.
2. Compare the SHA-256 before running the installer:

   ```powershell
   Get-FileHash .\MultiView_Vision_Annotator_v0.3.0_Windows_x64_Setup.exe -Algorithm SHA256
   ```

   Expected: `3a333428b26c49ca0f212e9e3527f53aa9411c3a37eaf6e862972ec6ae8b63ca`
3. Back up/export existing annotations and exit older instances. Install as a regular user on Windows 10/11 x64; the package is unsigned and must meet your endpoint approval policy.
4. Start MultiView Vision Annotator from Start or the desktop shortcut. Your default browser opens the local editor on `http://127.0.0.1:8765`. No separate Python, Node.js, npm, or model installation is required.
5. Save/export before exiting using the tray icon. The legacy data folder `%LOCALAPPDATA%\PitchStudio Annotator\Data` is intentionally retained. Uninstall does not remove projects.

## What is included

- Single-camera and synchronized multi-camera annotation with per-camera frame skips, zoom and pan.
- Reusable portable JSON input/output including synchronization and resume state.
- Local ID merge and range reassignment, global ID linking, colour groups, and occlusion attributes.
- Duplicate ID checks, confirmed bulk delete and JSON replacement, local/global track coverage and annotation statistics.
- Windows x64 offline runtime, compiled frontend, Python 3.13.17 and PyAV 18.1.1.
- No private project data, media, model weights or credentials.

## Release integrity and test evidence

| Item | Value |
| --- | --- |
| Installer size | 57,993,057 bytes |
| SHA-256 | `3a333428b26c49ca0f212e9e3527f53aa9411c3a37eaf6e862972ec6ae8b63ca` |
| Exact runtime source | [merged implementation commit](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/commit/9515c42bde7f62066bcdae994a7b17974a5148dffa9a1abb234574ea1b5e88af) |
| Build | Linux-cross-built NSIS using the embedded Windows runtime; not PyInstaller |
| Independent archive/payload checks | 7-Zip archive test passed; all 1,610 manifest-listed files matched |
| Prior developer tests | 106 backend tests and 204 frontend tests passed on Linux |
| Windows check | Maintainer reported this installer worked successfully; no independent clean-Windows install/uninstall matrix performed |

The machine-readable [release metadata](mva-v0.3.0-windows.json) records the original build manifest hash. The archived [offline packaging recipe](../../packaging/mva-offline-windows/BUILD.md) is the one included in the original installer and is distinct from the current native Windows development recipe. The current repository's documentation and demo additions do not require replacing the tested application binary.

Developer verification (optional, without executing the EXE):

```bash
python scripts/verify_windows_release.py MultiView_Vision_Annotator_v0.3.0_Windows_x64_Setup.exe
```

Pass `--extracted PATH` after extracting with 7-Zip to verify every manifest-listed file. See [Windows instructions](../PITCH_WINDOWS.md). A checksum establishes byte identity, not code signing, a malware scan, or a guarantee of safety. Use trusted recordings. The [previous security review](../SECURITY_REVIEW.md) notes a residual Pillow 13.0.0 ImageMath advisory; it is not used by MVA's normal annotation path. No fresh independent security certification is claimed.

## Source, notices and third-party libraries

MVA's own source is MIT-licensed. The installed package includes its original source, MIT attribution, Python and dependency notices, GPL-3 license text, the actual PyAV source and exact FFmpeg vendor build recipe. The unmodified multimedia wheel includes GPL components. See [the exact source catalog](../../packaging/mva-offline-windows/video-library-sources.json), including direct upstream archive URLs and SHA-256 values, and [third-party notices](../../packaging/mva-offline-windows/THIRD-PARTY.txt). The release includes `mva-v0.3.0-third-party-sources.tar.gz` with all **22** catalog-listed matching archives, the vendor build recipe, patches, source catalog and GPL notice. Every archive matched the upstream pinned SHA-256 and was checked again inside the completed bundle (SHA-256: `dd256419d692d34adc95e781d8985be8d0f0ac4de58818172fb2c7d4db939d18`). The original bwlame URL returned HTTP 404; the original archive was recovered from [the matching vendor workflow artifact](https://github.com/PyAV-Org/pyav-ffmpeg/actions/runs/42721322180/artifacts/13721270512) and matched its pinned digest exactly. See [source verification](mva-v0.3.0-source-verification.json) and the release's `source-verification.json` asset. This provides durable matching source access without depending on the broken link. Maintain source availability for as long as the binary is distributed; this is not a legal certification.

Thanks to the original FrameInsight contributors; the original copyright and MIT license are preserved.
