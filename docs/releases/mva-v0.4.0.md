# MultiView Vision Annotator v0.4.0 — Annotation review and cleanup

## Changes since v0.3.0

- Save and exit in the editor, with graceful offline Windows tray/server shutdown (#4).
- Preview and remove eligible zero-frame local IDs across one camera or the session; keep global players and real observations (#4).
- Independently scroll and search local/global tracks in the inspector (#4).
- Delete a complete camera-local track directly from Statistics; filter zero boxes, confirm exact counts, and undo (#5).
- Community standards, contributor templates, security reporting and accessibility guidance (#6).
- Occlusion review per camera: overlapping pair ranges, mean/peak IoU and smaller-box overlap, missing-position filter, source-frame preview, explicit front/back range assignment, protected existing labels, undo and diagnostic JSON report (#7).

No new annotation schema version: camera sync, source frame indices, boxes, IDs, groups, occlusion positions/fractions and resume state retain the existing portable format. IoU is a review signal, not automatic depth or measured occlusion.

## Install and verify

Download the Windows 10/11 x64 setup and SHA256SUMS.txt from [GitHub Releases](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/releases). Compare the published installer hash with `Get-FileHash .\MultiView_Vision_Annotator_v0.4.0_Windows_x64_Setup.exe -Algorithm SHA256`. Back up/export annotations, close all previous instances, install as a regular user and launch from Start. The existing %LOCALAPPDATA%\PitchStudio Annotator\Data location remains unchanged. Uninstall preserves user data. For rollback, restore the backup with the old release instead of opening a changed database.

The installer is unsigned, Linux-cross-built with the versioned offline NSIS recipe and pinned Windows CPython 3.13.17 / PyAV 18.1.1 wheels. Release assets record exact source revision, SHA-256 and payload verification. Native Windows installation, upgrade, UI and shutdown testing are required before team rollout; Linux tests do not prove Windows execution. No private recordings or annotation data are included. The matching multimedia source archive is identical to the verified v0.3.0 source bundle because the native wheel and its dependency build are unchanged; see its catalog and verification records.

See [workflow](../MVA_WORKFLOW.md), [Windows build](../PITCH_WINDOWS.md), [security](../../SECURITY.md) and [v0.3.0 release](mva-v0.3.0.md). Original FrameInsight MIT copyright and third-party notices remain intact.
