# Draft: From tracking predictions to reviewable ground truth with MultiView Vision Annotator

*Editorial draft for maintainer review; not yet published. The illustrations are AI-generated fictional scenes. Add an actual editor screen recording and verify all platform-specific requirements before posting.*

Training an object detector is only one part of building a reliable multi-camera tracking system. Once a tracker is deployed, the harder question is often how to identify its errors and create consistent reference annotations. Predictions may be largely useful while still containing missed detections, mistaken bounding boxes, identity switches and unwanted objects.

Starting every annotation from scratch wastes much of that information. In a multi-camera setup, it also creates an extra problem: a person can appear in one camera, disappear from another, or acquire several local track IDs even though they are the same individual.

**[MultiView Vision Annotator (MVA)](https://github.com/afaq-ahmad/MultiView-Vision-Annotator)** is an open-source, local-first tool designed for reviewing and correcting this type of data.

![Illustrative football annotation preview](images/demo-annotation-preview.jpg)

*Rendered demo annotation coordinates on synthetic sports imagery; this is not a screenshot or measured ground truth.*

## Keep geometry and identity separate

Each recording has its own local tracking IDs. A shared global identity can connect local tracks across recordings without implying that a person has to be visible in every camera. Colour groups provide another level of organization, for example team or role. The annotation format stores full bounding boxes in original source pixels, frame indices, and optional occlusion information.

This separation matters because a tracker may correctly locate a player while using the wrong ID. It should be possible to fix the identity over a frame range or merge track fragments without redrawing the boxes. Similarly, an incorrect group can be corrected at the shared-person level rather than repeated on every frame.

## An example workflow

- Prepare original camera videos and convert model predictions into MVA's documented portable annotation JSON.
- Import the manifest, validate its camera mapping, and set per-camera synchronization offsets.
- Review the synchronized frames, adjust boxes and correct local or global IDs.
- Use statistics to find internal frame gaps, unlinked tracks or duplicate identities. Review those candidates instead of assuming gaps automatically mean missed detections.
- Export the annotations, synchronization and review progress in the same portable format, so the session can be resumed later.

The application uses a Python/FastAPI backend and a React/TypeScript frontend. Recordings, annotations and processing remain local. It works with single-camera projects as well as linked multi-camera sessions.

## Try it without private match footage

The repository includes a reproducible synthetic four-camera practice example. It creates short videos and a starter manifest, including deliberately missing annotations for practicing review and reporting. It uses repeated stills, not real temporally synchronized camera captures, and the illustrative cross-camera identities are not verified ground truth.

Follow the [demo guide](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/blob/main/docs/DEMO.md) after installing from source. For actual ground-truth work, use your own videos and review all visible objects, frame alignment and identity assignments.

Although sports tracking motivated the workflow, the tool is not limited to football. Basketball, cricket, hockey, pedestrians and events can use the same data model.

## What's next

Useful contributions include tested dataset converters, practical camera workflows, clearer documentation and reproducible issue reports. Feedback from computer-vision practitioners who work with imperfect tracking predictions is especially welcome.

MVA is MIT-licensed and independently maintained. It builds on the open-source FrameInsight annotation engine; thanks to its original contributors. See the repository's license and Credits section for attribution.
