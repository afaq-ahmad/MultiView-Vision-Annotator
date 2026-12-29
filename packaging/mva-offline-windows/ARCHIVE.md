# Archived v0.3.0 offline packaging recipe

These files are the exact historical recipe included inside the tested installer. It was prepared against runtime source commit `9515c42bde7f62066bcdae994a7b17974a5148dffa9a1abb234574ea1b5e88af`, **not the current main branch**. Do not launch this historical build against current main without updating the source inventory and re-validating its dependencies. The exact package is identified by the SHA-256 and source revision in [release metadata](../../docs/releases/mva-v0.3.0-windows.json).

The archived `source-tree.json` pins the original source file bytes. The `video-library-sources.json` catalog is authoritative for the actual **18.1.1** PyAV Windows wheel; the historical upstream `packaging/third-party/sources.json` describes a different 18.1.0 wheel and must not be used for this installer. Two vendor build/source archives were bundled in the tested EXE. Other matching archives and checksums are listed in the catalog. For durable public redistribution, preserve accessible copies of these sources and corresponding build recipes.

The original package was cross-built, not rebuilt in this release preparation. This recipe is provided for transparency and reproducibility research, not as an automatically validated current build.

## Collect the corresponding-source bundle

On a trusted network-enabled developer machine, use the catalog-driven source collection tool. It creates an archive only after every downloaded or cached source matches the pinned SHA-256. A failed download or mismatch blocks completion; existing releases are never silently overwritten.

```bash
python scripts/collect_mva_sources.py --cache .pitchstudio-build/mva-source-cache --output mva-v0.3.0-third-party-sources.tar.gz
```

This tool is intended to let the maintainer publish a durable matching source bundle alongside the installer. It requires network access to the official upstream archives or an already populated verified cache. All 22 pinned archives were subsequently recovered and SHA-256-verified; the exact bwlame archive was recovered from the matching vendor CI dependency artifact when its original URL returned HTTP 404. The verified bundle is distributed with the v0.3.0 release. See [source verification](../../docs/releases/mva-v0.3.0-source-verification.json).
