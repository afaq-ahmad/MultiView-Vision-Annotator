#!/usr/bin/env python3
"""Verify an MVA setup against the published release metadata without running it."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

DEFAULT_METADATA = Path(__file__).resolve().parents[1] / "docs/releases/mva-v0.3.0-windows.json"


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def check_digest(path, expected):
    if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError(f"Invalid SHA-256 in release metadata: {path.name}")
    if not path.is_file() or path.is_symlink() or digest(path) != expected:
        raise ValueError(f"Missing, unsafe, or checksum mismatch: {path}")


def verify_installer(installer, metadata):
    if Path(metadata["filename"]).name != metadata["filename"]:
        raise ValueError("Invalid installer filename in metadata")
    if installer.name != metadata["filename"]:
        raise ValueError("Installer filename does not match release metadata")
    if not installer.is_file() or installer.stat().st_size != metadata["size_bytes"]:
        raise ValueError("Installer size does not match release metadata")
    check_digest(installer, metadata["sha256"])


def verify_payload(directory, metadata):
    """Authenticate the extracted build manifest before checking its entries."""
    root = directory.resolve(strict=True)
    manifest_path = root / "build-manifest.json"
    check_digest(manifest_path, metadata["build_manifest_sha256"])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest["app_version"] != metadata["version"]
            or manifest["source_commit"] != metadata["source_commit"]):
        raise ValueError("Build manifest version/source commit mismatch")
    for name, expected in manifest["files"].items():
        path = PurePosixPath(name)
        if (not path.parts or path.is_absolute() or ".." in path.parts
                or "\\" in name or ":" in name):
            raise ValueError(f"Unsafe manifest path: {name}")
        local = root.joinpath(*path.parts)
        # Refuse symlinks in any manifest path, including intermediate folders.
        if any(p.is_symlink() for p in [local, *local.parents] if p != root and root in p.parents):
            raise ValueError(f"Unsafe symlink: {name}")
        if not local.resolve().is_relative_to(root):
            raise ValueError(f"Manifest path escapes extracted directory: {name}")
        check_digest(local, expected)
    return len(manifest["files"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--extracted", type=Path, help="Optional directory previously extracted with 7-Zip")
    parser.add_argument("--write-checksum", type=Path, help="Create a new SHA256SUMS file after verification")
    args = parser.parse_args(argv)
    try:
        meta = json.loads(args.metadata.read_text(encoding="utf-8"))
        verify_installer(args.installer, meta)
        if args.extracted is not None:
            count = verify_payload(args.extracted, meta)
            print(f"Verified {count} manifest files")
        if args.write_checksum is not None:
            with args.write_checksum.open("x", encoding="ascii", newline="\n") as output:
                output.write(f"{meta['sha256']}  {meta['filename']}\n")
        print(f"Verified {args.installer.name} ({meta['size_bytes']} bytes)")
        print(f"SHA-256: {meta['sha256']}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
