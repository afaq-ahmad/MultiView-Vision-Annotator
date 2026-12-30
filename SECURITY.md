# Security policy

## Supported versions

| Version | Security maintenance |
| --- | --- |
| Latest stable release (currently in the 0.3.x series) | Reports accepted; fixes prioritized on a best-effort basis |
| Current default branch | Reports accepted; development changes are not stable releases |
| Older releases | No regular backports; update to the latest stable release |

MVA is maintained on a best-effort basis. There is no guaranteed response or patch deadline.

## Report a vulnerability privately

Use [GitHub private vulnerability reporting](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/security/advisories/new) when enabled, or visit the [Security advisories](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/security/advisories) page and select **Report a vulnerability**.

If the private reporting form is unavailable, use a contact method voluntarily listed on the [maintainer's GitHub profile](https://github.com/afaq-ahmad), if available. If no private channel is available, open a public issue titled "Request for private security contact" with no vulnerability details, affected data, or identifying information; wait for a private channel before sharing details.

Include the affected version or commit, operating system, installation method, affected component, reproducible steps using safe synthetic data, potential impact, and any suggested mitigation. Please avoid sending private recordings, personal annotation data, credentials, or unnecessary exploit artifacts.

Do not post vulnerabilities, exploits or sensitive evidence in public issues, pull requests or discussions. Allow time for investigation and coordinate disclosure with maintainers. Only test systems and data you own or have explicit permission to test; do not access other people's files or disrupt services.

The maintainer will assess reports as capacity permits, work toward a fix or mitigation, and coordinate publication through GitHub security advisories where appropriate. Ordinary non-security bugs belong in [Issues](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/issues/new/choose).

## Safe deployment

- Run MVA locally as an unprivileged user; the supported application is loopback-only and has no multi-user authentication. Do not expose it to a network or the public internet.
- Use trusted recordings, manifests and backups. Protect local databases, frame caches and exported annotations; back up before upgrades or destructive edits.
- Obtain installers from [official GitHub Releases](https://github.com/afaq-ahmad/MultiView-Vision-Annotator/releases), compare SHA-256 with the published checksum, and follow your organization's software approval policy. A matching checksum is not a security certification or code signature.
- Keep the OS, browser and dependencies updated. Review bundled third-party components and release-specific notices when distributing software.

See [the historical security review](docs/SECURITY_REVIEW.md) and [Windows setup and build guide](docs/PITCH_WINDOWS.md). The review is a limited, dated assessment, not an ongoing guarantee.
