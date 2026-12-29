#!/usr/bin/env python3
"""Create four short synthetic camera videos and an editable MVA JSON manifest.

Run using the project's Python environment (requires PyAV and Pillow).
The generated clips repeat stills; IDs and gaps are illustrative, not verified
cross-camera correspondences or a tracking/temporal synchronization benchmark.
"""
import argparse
import json
from pathlib import Path

import av
from PIL import Image

# Coordinates within each 836x470 quadrant. The demo deliberately leaves
# some objects unlabelled and one track with a gap, to practise review.
# Local ID, illustrative global ID (None = unlinked), full-object box.
TRACKS = [
    [(1, 1, [433, 298, 464, 370]), (2, 2, [547, 200, 571, 249]),
     (3, 3, [756, 259, 794, 317]), (4, 4, [317, 195, 342, 242]),
     (5, None, [456, 172, 480, 217])],
    [(11, 1, [715, 219, 747, 281]), (12, 2, [526, 250, 560, 324]),
     (13, 3, [93, 187, 129, 243]), (14, 4, [65, 145, 91, 195]),
     (15, None, [400, 115, 414, 153])],
    [(21, 1, [466, 167, 491, 218]), (22, 2, [420, 170, 443, 217]),
     (23, 3, [555, 152, 578, 195]), (24, 5, [322, 282, 351, 350]),
     (25, None, [296, 129, 314, 170])],
    [(31, 1, [400, 244, 437, 304]), (32, 2, [445, 211, 476, 263]),
     (33, 3, [634, 195, 657, 246]), (34, 4, [274, 146, 296, 193]),
     (35, None, [162, 126, 178, 164])],
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for demo assets")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    source = Path(__file__).resolve().parents[1] / "docs/images/demo-football-views.jpg"
    with Image.open(source) as sheet:
        sheet = sheet.convert("RGB")
        width, height = sheet.width // 2, sheet.height // 2
        cameras = []
        frames, fps = 40, 20
        for i, rows in enumerate(TRACKS):
            x, y = (i % 2) * width, (i // 2) * height
            rgb = sheet.crop((x, y, x + width, y + height))
            filename = f"demo-C{i + 1:02d}.mp4"
            with av.open(str(args.output / filename), "w") as output:
                stream = output.add_stream("libx264", rate=fps)
                stream.width, stream.height = width, height
                stream.pix_fmt = "yuv420p"
                stream.options = {"preset": "fast", "crf": "20"}
                for _ in range(frames):
                    frame = av.VideoFrame.from_image(rgb)
                    for packet in stream.encode(frame):
                        output.mux(packet)
                for packet in stream.encode():
                    output.mux(packet)
            annotations = []
            for f in range(frames):
                for local, global_id, box in rows:
                    if local == rows[0][0] and 12 <= f < 18:
                        continue
                    annotations.append({
                        "frame": f, "local_id": local, "global_id": global_id,
                        "bbox": box, "occlusion": "unknown",
                        "occlusion_fraction": None,
                        "note": "Synthetic practice annotation",
                    })
            cameras.append({
                "camera_id": f"C{i + 1:02d}", "video_name": filename,
                "width": width, "height": height, "fps": fps,
                "frame_count": frames, "skip_frames": 0,
                "annotations": annotations,
            })
    document = {
        "format": "pitchstudio.annotations", "version": 1,
        "name": "Football — synthetic four-camera demo",
        "coordinate_system": "original_video_pixels", "frame_index_base": 0,
        "review_status": "draft",
        "people": [{"global_id": g, "color_group": group, "name": f"Demo {g}"}
                   for g, group in [(1, "Blue"), (2, "Red"), (3, "Red"),
                                    (4, "Blue"), (5, "Goalkeeper")]],
        "cameras": cameras,
    }
    (args.output / "annotations.json").write_text(
        json.dumps(document, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(f"Created four videos and annotations.json in {args.output.resolve()}")


if __name__ == "__main__":
    main()
