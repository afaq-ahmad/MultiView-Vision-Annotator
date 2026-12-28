# Portable format: pitchstudio.annotations v1

This format is the interchange contract, not a detector debug dump. JSON UTF-8, no duplicate keys or NaN. Coordinates are original source pixel XYXY, positive area; right/bottom may equal image dimensions. Frames are zero-based decoded source frame indices. Dimensions and FPS refer to the actual source video. No 3D coordinates are implied.

```json
{
  "format": "pitchstudio.annotations",
  "version": 1,
  "name": "Example event",
  "coordinate_system": "original_video_pixels",
  "frame_index_base": 0,
  "review_status": "draft",
  "people": [
    {"global_id": 10, "name": "Player 10", "color_group": "Blue"},
    {"global_id": 11, "name": "Player 11", "color_group": "Red"}
  ],
  "cameras": [
    {
      "camera_id": "C130", "video_name": "event-C130.mp4",
      "width": 3840, "height": 2160, "fps": 20, "frame_count": 180,
      "skip_frames": 4,
      "annotations": [
        {"frame": 4, "local_id": 7, "global_id": 10,
         "bbox": [1000, 640, 1070, 840], "occlusion": "front"},
        {"frame": 4, "local_id": 8, "global_id": 11,
         "bbox": [1030, 650, 1100, 850], "occlusion": "back",
         "occlusion_fraction": 0.35}
      ]
    },
    {
      "camera_id": "C131", "video_name": "event-C131.mp4",
      "width": 3840, "height": 2160, "fps": 20, "frame_count": 180,
      "skip_frames": 0,
      "annotations": [
        {"frame": 0, "local_id": 21, "global_id": 10,
         "bbox": [200, 450, 240, 570], "occlusion": "unknown"}
      ]
    }
  ]
}
```

## Field rules

- `people`: unique positive integer global IDs; `color_group` is optional free text/null, max 60 chars. All rows that reference a global ID must reference a declared person. Many local track IDs can reference one global ID, including in the same camera at disjoint times.
- `cameras`: 2–64 in the format; grid displays up to 6 at once. Unique case-insensitive IDs. `video_name` is filename only; no relative/absolute file path. Import explicitly maps ID to indexed video. Verify same footage; dimensions/count/FPS alone do not certify content.
- `skip_frames`: integer 0 through count-1; decoded frame at skip corresponds to common time 0. If optional `offset_seconds` is present, it is authoritative: common time = elapsed source PTS + offset. Export includes it for fractional alignments; skip is then the source frame covering common time 0 (clamped to the recording boundary). Exact sync uses actual PTS, not assumed FPS.
- `local_id`: positive integer or null (unassigned). No same local ID twice on one camera/frame. Unknown local IDs get unique provisional IDs on import. `global_id`: positive integer or null (unlinked). An inconsistent global claim across one local track, or two simultaneous tracks claiming a shared global ID, is not assigned on import.
- `bbox`: full player extent XYXY; one box per visible observation. Partial occlusion may cause overlapping boxes. No row means no annotated box; it may indicate absence, missed detection, or a not-yet-reviewed frame. Never infer physical absence or negative training labels from missing rows in an unreviewed file.
- `occlusion`: unknown, clear, front, back, occluded (depth unclear). Optional `occlusion_fraction`: null or float 0–1 representing estimated occluded proportion; independently of box overlap/IoU. `truncated`: boolean/null. `source_id` and `note` are optional limited provenance, not algorithmic evidence.
- Limits: 64 MiB JSON, 250,000 total boxes, 200,000 per camera. Split very large footage into deliberately defined events with matching source frame mapping. Portable exports are draft until humans verify them.
- Canonical schema: `backend/app/pitch_format.py`. Regenerate JSON Schema: `python -c "import json; from backend.app.pitch_format import Dataset; print(json.dumps(Dataset.model_json_schema(),indent=2))"` (installed backend environment).

## Converter

`scripts/convert_sportsflite.py` reads the visualization JSON only; no videos, networking or models. It requires original_video_pixels/zero-based indexing and checks source frame = tracking frame + skip. It selects observed detection rows; excludes prediction-only rows; drops invalid geometries, retains valid non-forwarded boxes by default. Duplicate local claims get null IDs rather than dropping boxes. Zero IDs remap to a new positive unused ID (source notes record the remap). Pipeline occlusion labels and groups are suggestions. Use counts printed at conversion for QA. Check your source schema before using this adapter with newer debug versions.

For future systems, just emit the portable schema directly. CSV can be converted to this JSON by grouping rows by camera, joining camera metadata and global person-to-group table; JSON is preferred because identities and camera metadata are not repeated on every box.


Optional `reviewed_frames` on each camera lists source indices marked complete and checked for all people in the native review workflow. The export remains draft because identity associations may have changed and structural completion is not independent ground truth verification. For a new predicted import, external review marks are ignored. For a previously exported checkpoint, the user can explicitly restore checked-frame progress; the dataset as a whole remains draft.

## Checkpoint extensions in version 0.2.0 (same format/version 1)

Portable input and output use the same schema. Older v1 files remain readable; new optional properties may need to be removed to load with the older v0.1.0 application.

- `checkpoint`: optional object, example `{"camera_id":"C130","time_seconds":1.25}`. Stores selected camera and shared timeline cursor. Export populates it from the current paused position. Fresh import opens at the saved camera/time after the frame ledger is ready; time is bounded by the session duration.
- `source_sha256`: optional 64-digit hex source recording SHA-256, stored per camera. Hash mismatch rejects import rather than accidentally overlaying metadata on a different but same-sized recording. No hash is invented for old files without this field.
- `skip_frames` and `offset_seconds`: export always saves both. If an exact seconds offset exists, it takes precedence, including positive delays and fractional alignment. The source-frame count, FPS and dimensions are still checked. `skip_frames` alone suffices for older algorithm inputs.
- `reviewed_frames`: optional array of source-frame indices marked complete. Import does not mark predicted labels verified. Explicitly opt into restoring your previous checkpoint; this preserves the reviewed-frame progress and explicit global links (including unresolved overlapping global claims). A track claiming different global IDs at different frames is still ambiguous and left unassigned. Final export remains draft.
- Plain portable annotations represent observed/labeled boxes, IDs, occlusion and review progress, not native undo history or all internal annotation objects. Keep a full project backup when those are needed. The data can be consumed independently by training/evaluation scripts.

