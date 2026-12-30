# Contributing to MultiView Vision Annotator (MVA)

Thank you for helping improve MVA. We welcome bug reports, documentation, accessibility feedback, tests and code contributions. Read our [code of conduct](CODE_OF_CONDUCT.md), [security policy](SECURITY.md) and [accessibility statement](ACCESSIBILITY.md).

## Report issues

Use [MVA's issue forms](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/issues/new/choose) for a bug, feature idea or accessibility report. Search existing issues first and keep each report focused. Include your MVA version or commit, OS, installation method, browser, reproduction steps, expected behavior, and relevant source frame numbers, camera/local/global IDs, or class names. Include sanitized logs or synthetic media where useful. Do not post private footage, credentials, customer data or personal annotations. Report vulnerabilities privately per SECURITY.md.

## Develop and test

Follow the [README](README.md) and [Windows source setup](docs/PITCH_WINDOWS.md). Use a separate, temporary `PITCHSTUDIO_DATA` directory for development and acceptance tests; never test against an annotator's working database. Create a branch from the current default branch or fork the repository, make a focused change and open a pull request.

From the repository root on Linux after setup:
```bash
.venv/bin/python -m pytest -q
cd frontend
npm ci
npm test
npm run build
```

On Windows, use `.\.venv\Scripts\python.exe -m pytest -q` and the equivalent `npm.cmd` commands. Run relevant browser tests for changed workflows and a native Windows smoke test for installer changes. Report unavailable environments and skipped tests honestly.

## Quality checklist

- Preserve saved labels, exact frame indices, synchronization, identity scope, and undo/redo. Test older backups and portable JSON compatibility; breaking format changes require explicit versioning.
- Never silently overwrite a human correction, fill an explicit deletion barrier, reassign an identity, or omit a class from delivery. Display filters must not alter exported labels. Keep manual annotation usable offline without model downloads.
- Verify destructive operations, confirmation previews, shared-recording behavior and stale-revision safeguards.
- Check keyboard navigation, accessible labels/focus, readable errors, laptop screens, and the complete review/export flow where relevant.
- Update the [workflow guide](docs/MVA_WORKFLOW.md), [portable JSON reference](docs/PITCH_FORMAT.md), and user-facing docs for changed behavior.
- For packaging, document the exact source and dependencies, verify checksums and run platform-specific tests. Do not commit generated installers, local databases, videos or private metadata to Git.

Use the pull request template to summarize the change, link related issues and record verification. By contributing, you agree that your contribution is provided under this project's [MIT license](LICENSE). Third-party code and assets need compatible licensing and attribution.
