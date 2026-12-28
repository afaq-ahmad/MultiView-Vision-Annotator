# Verification results — 0.2.0

## New-release verification (28 December 2026)

- Backend: final full regression suite: **414 passed, 4 intentionally skipped legacy updater integration cases, 2 deprecation warnings**. Targeted portable and multicamera suite: 45 passed.
- Frontend: 201 passed in 30 test files; TypeScript/Vite production build succeeded (bundle-size warning). New tests cover numeric ID range parsing, batch deletion, stale/missing ID rejection, and checkpoint selection.
- New exact portable round-trip tests: fractional offset, skip covering source frame rather than nearest, cursor, source SHA-256 mismatch rejection, explicitly restored reviewed-frame progress, and saved identity links even if not yet resolved. Bulk-deletion backend persistence and undo restore the geometry and camera links while preserving other cameras/global parents.
- Actual event 000282 metadata: all 13,494 boxes preserved in a fresh project and the resulting portable JSON matched the original exported checkpoint exactly. Tested against matching synthetic frame ledgers; original footage not provided. The raw private event is not shipped.
- Synthetic live frozen Linux application test: six generated 640×360 MP4s indexed, HTTP HTML/exact frame and WebSocket connected, exported all six camera hashes and resume cursor, re-imported into a second project from the same videos, and the resulting JSON exactly matched. Source launcher and PyInstaller onedir Linux self-tests passed. Packaging recipe was tested on Linux, not a Windows executable.
- Runtime Python dependencies re-audited (including added websockets 17.4): still only the previously documented unfixed Pillow advisory. No model execution or updater routes have been restored.
- Pending workstation checks: browser editing interaction (no functioning Chromium binary available in environment), Windows PowerShell setup/build and resulting Windows EXE, true 4K multi-camera responsiveness.

## Prior release verification (0.1.0)

## Automated checks

- Backend regression suite: 410 passed, 4 skipped, 2 warnings. Four upstream updater-integration cases are intentionally skipped because their routes/startup behavior were removed; remaining updater module tests are retained as upstream regression references. Warnings: Starlette TestClient httpx deprecation and Pillow getdata deprecation in an upstream test.
- Frontend: 196 tests passed in 29 files, including four new range-edit/viewport tests. TypeScript + production Vite build succeeded; Vite reports a bundle-size warning.
- New backend tests: six-camera import/export, missing camera visibility, global conflict handling, non-overwrite, invalid frame/box/skip, duplicate JSON keys, converter, absence of updater endpoints.
- Live API smoke test: generated six synthetic 640×360, 20 fps, 10-frame MP4s; all indexed successfully. Imported a portable six-view session via HTTP, fetched an exact source frame (HTTP 200).
- Browser interaction smoke test could not run: Chromium wrapper existed but its actual browser executable was missing. Real 4K simultaneous decode/playback, UI interaction and Windows installation remain to be verified on a team workstation. The supplied frontend source and production build are available.

## Converter validation against an actual event

Private sample metadata (not shipped): event 000282 player visualization. Tested the conversion and backend full import/export against a synthetic matching frame ledger (not the real recordings).

| Camera | Observed boxes | Source skip |
|---|---:|---:|
| C130 | 4,388 | 4 |
| C131 | 1,127 | 0 |
| C132 | 5,605 | 0 |
| C133 | 2,374 | 0 |
| Total | 13,494 | |

- Excluded 188 prediction-only rows.
- 4,047 observed boxes had missing local ID → individually provisional IDs; 31 ambiguous global tracks remained unassigned; 78 local-to-global track assignments accepted.
- 28 candidate global players. Import and subsequent export preserved all 13,494 observed boxes; source frame offsets preserved. No accuracy claim: identities and geometry must be reviewed by annotators against the actual camera videos.
- The sample debug metadata and converted file are intentionally not included in this source archive.

## Before team rollout

1. Install on an unprivileged Windows/Linux test workstation. Open the six-view workspace and test one short event.
2. Match the four/six exact original recordings; confirm sync with a clearly visible event. Compare source frame numbers to FrameSync output; use the integer skip or manual timestamp adjustment.
3. Inspect zoom/pan, frame stepping, save/reopen, full-box edits, deletion, range ID reassignment, group assignment and occlusion. Confirm native validation and exported coordinates in an overlay independent of the editor.
4. Measure cache disk, memory, first decode time and frame-stepping latency with 4K recordings. Reduce the visible pane count while working if needed; investigate proxies only if necessary while preserving original frame-index/coordinate mapping.
5. Independently review a small set of labels before creating held-out ground truth. Keep original suggestions and frozen exports separate; record annotation policy, reviewer, event and version.
