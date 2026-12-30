# Accessibility statement

MultiView Vision Annotator aims to make local image/video-frame annotation and multi-camera review usable by people with different visual, motor and cognitive needs. Accessibility improvements and reports are welcome. We do not claim conformance with WCAG or certification by an accessibility auditor.

## Environments

The supported desktop workflow uses a modern Chromium-based browser (such as Chrome or Edge) on Windows x64 with the published installer, or a supported source setup on Windows/Linux. See the [installation guide](docs/PITCH_WINDOWS.md) and [README](README.md). Other browsers, mobile devices and assistive-technology combinations have not been comprehensively validated.

## Current features and limitations

- The editor offers keyboard shortcuts for selected annotation actions, frame navigation and undo/redo, plus independent zoom and pan controls. Consult the [workflow guide](docs/MVA_WORKFLOW.md).
- Textual IDs, statistics, coverage and downloadable reports provide additional ways to inspect tracking data. Colour groups and box colours are used visually; distinguishing overlapping boxes on the canvas may still depend on colour and spatial context.
- Drawing/resizing precise bounding boxes and inspecting simultaneous footage depend heavily on visual canvas and pointer interactions. Full keyboard-only editing and screen-reader access to all canvas objects or timelines have not been verified.
- Focus order, accessible names, contrast, browser zoom/reflow, and screen-reader behavior need systematic evaluation, especially in dense multi-camera views. Smaller screens and magnification may reduce available editing space.
- Fast motion and large multi-view video workloads may be difficult for some users. Pause, step through frames, or work with fewer views as needed.

## Report an accessibility barrier

Use the [Accessibility report issue form](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/issues/new/choose). Describe the task, barrier, expected behavior, MVA version, operating system, browser, and any relevant assistive technology or zoom setting. Sharing disability or medical information is not required. Use synthetic or anonymized samples only; do not publish private footage or annotations.

If you cannot use the form, use a contact method voluntarily listed on the [maintainer's GitHub profile](https://github.com/afaq-ahmad), if available. Reports are reviewed on a best-effort basis.

## Improvement priorities

- Keyboard-only navigation and visible focus across dialogs and panels.
- Accessible labels and status/error messages for controls, including destructive actions.
- Non-colour identity cues and readable contrast.
- Accessible alternatives to canvas interactions and timeline coverage.
- Testing at increased zoom, smaller screens and with screen readers.

Contributors should consider these priorities when changing the interface; see [CONTRIBUTING.md](CONTRIBUTING.md).
