# Discoverability and release checklist

MVA's audience includes computer-vision engineers, sports analytics teams, research labs, data annotation teams, and multi-camera tracking practitioners. Lead with the practical problem: converting imperfect tracker predictions into reviewable, synchronized 2D annotations.

## 1. Make GitHub the canonical home

- Set About description: **Open-source, local-first image/video annotation for synchronized multi-camera tracking, bounding boxes, local/global IDs, and annotation QA.**
- Add relevant [GitHub topics](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics): `computer-vision`, `data-annotation`, `video-annotation`, `image-annotation`, `bounding-box`, `object-tracking`, `multi-object-tracking`, `multi-camera`, `sports-analytics`, `ground-truth`, `python`, `react`, `machine-learning`, `annotation-tool`.
- Set a social-preview image under Settings → General. Capture the real editor with the synthetic example and use a readable 1280×640 crop. The original sports imagery is synthetic; do not present the rendered contact sheet as a UI screenshot.
- Publish a versioned GitHub Release with a **Windows x64 installer**, release notes, digest, license notices and direct download link after native Windows smoke tests. Test install, launch, import/demo, save, reload and uninstall. Clarify unsigned installer status and never instruct users to bypass OS warnings blindly. Keep source install instructions for Linux.
- Record a 60–90 second demo showing actual import, synchronization, linking, coverage, export and resume. Add real editor screenshots to the README after capturing them from the app.
- Enable Discussions if useful; keep bug reports and feature requests in Issues. Pin a getting-started issue, add good-first-issue labels, and respond to actual feedback. No artificial stars, mass posting, or automated engagement.

## 2. Reach the right technical audience

| Channel | Approach | When |
| --- | --- | --- |
| [Awesome Data Annotation](https://github.com/taivop/awesome-data-annotation) | Review the contribution rules, then propose one concise annotation-tool entry through a PR. | After the public release and demo are ready |
| [Awesome Open Data Annotation](https://github.com/zenml-io/awesome-open-data-annotation) | Check criteria and maintenance requirements; propose an entry in the relevant category. | After launch |
| [DEV Community](https://dev.to/) | Publish a technical walkthrough: import predictions, repair IDs, check coverage and export. Use relevant tags like `python`, `computervision`, `machinelearning`, `showdev`; check tag and AI policies, disclose AI-assisted draft/imagery as applicable. | Launch week |
| LinkedIn | Share a short real demo clip with the engineering problem and ask for workflow feedback from CV/ML and sports-tracking practitioners. | Launch week |
| [Show HN](https://news.ycombinator.com/showhn.html) | Submit the runnable project when outsiders can actually try it. Write your own post; the [HN guidelines](https://news.ycombinator.com/newsguidelines.html) prohibit AI-generated text. Avoid vote or comment solicitation. | After reproducible setup |
| [OpenCV Forum](https://forum.opencv.org/) and relevant CV/ML communities | Post a useful technical example only where community rules permit self-promotion. | After real users can try the tool |
| [SourceForge](https://sourceforge.net/) | Optional listing/mirror after establishing a reliable update process; point people to GitHub as the canonical repository. | Later |

Do not submit a listing or post until the maintainer has checked the current community rules and approved the content. An entry is not guaranteed to be accepted.

## 3. Measure progress

Track GitHub traffic, release downloads, meaningful issues/discussions, contributed integrations and repeat users. Prioritize feedback on setup friction, interoperability, annotation throughput and QA. Avoid unsupported accuracy or performance claims. Invite contributors to propose converters from MOT, COCO, CVAT or other tracking formats; document them as planned until implemented and tested.

See [article draft](LAUNCH_ARTICLE.md) for a technical write-up to review before publishing.
