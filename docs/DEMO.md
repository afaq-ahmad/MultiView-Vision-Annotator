# Try MVA with four synthetic football cameras

No real match footage, cloud account or model weights are required. This practice example uses AI-generated fictional football imagery divided into four camera perspectives. The short videos repeat still frames; they are not physically synchronized recordings. The boxes, cross-camera links and missing intervals are illustrative draft data for learning the editor, not a benchmark or validated ground truth.

![Four-camera input imagery](images/demo-football-views.jpg)

## Generate the practice dataset

Follow the [setup guide](../README.md#quick-start-local-only) first. In the source repository, run the generator using the application environment (PyAV and Pillow are already dependencies):

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe scripts\make_synthetic_demo.py demo-football
```

Linux:

```bash
.venv/bin/python scripts/make_synthetic_demo.py demo-football
```

Choose a new output directory if it already exists. The generator creates four 836 × 470 MP4s at 20 fps, each with 40 frames, and `annotations.json` with 776 draft boxes across 20 local tracks, five illustrative global IDs, four unlinked tracks and four deliberate internal gaps. It does not overwrite any file or contact the network. A source installation is required to run the generator; users of a packaged EXE may generate the demo on a developer machine and copy its output folder.

## Import and practise

1. Start MVA and create a new project named **Football demo**, class **Player**.
2. Add all four generated MP4 files. Wait until every video is indexed and ready.
3. Choose **Multiple cameras** and **Import portable annotation JSON**. Select `annotations.json`, validate it and map C01–C04 to the corresponding `demo-C01.mp4`–`demo-C04.mp4` recordings. Confirm.
4. Open the session. Select different cameras, step frames, zoom/pan and adjust a box. Try linking a currently unassigned local track to a person after checking for conflicts.
5. Open **Statistics**. Inspect per-camera counts, local-only IDs and missing frames in the first track of each camera (source frames 12–17).
6. Try a range reassign, or bulk-delete an unwanted track after preview and confirmation. Export portable JSON, then reimport into a new project with the same original files to resume.
7. For a real annotation project replace all sources and the manifest with your own data. The demo covers only a small subset of visible players by design.

![Illustrative rendered annotation preview from the demo manifest](images/demo-annotation-preview.jpg)

The preview is a visualization of actual demo JSON coordinates and IDs, not an application screenshot. The expected import was checked using the real MVA API: four ready videos, 776 boxes, no warnings.

## Assets and provenance

The football, basketball, cricket and field-hockey images are generated with AI for this repository, depict fictional scenes and contain no supplied private footage. Basketball and cricket/hockey images are illustrations only, not annotated demo datasets. Treat all imagery as illustrative; do not use these assets for model performance measurement. The software is MIT-licensed; see [LICENSE](../LICENSE).
