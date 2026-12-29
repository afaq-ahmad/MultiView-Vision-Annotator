#!/usr/bin/env python3
"""Collect checksum-pinned corresponding source archives for the v0.3.0 Windows package."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "packaging/mva-offline-windows"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(entry, cache):
    name = entry["filename"]
    expected = entry["sha256"]
    if (Path(name).name != name or "/" in name or "\\" in name
            or name in (".", "..") or not re.fullmatch(r"[a-f0-9]{64}", expected)
            or not entry["url"].startswith("https://")):
        raise ValueError("Invalid catalog entry")
    target = cache / name
    if target.is_file() and sha256(target) == expected:
        return target
    temp = cache / (name + ".part")
    try:
        with urllib.request.urlopen(entry["url"], timeout=120) as response, temp.open("wb") as out:
            if not response.geturl().startswith("https://"):
                raise ValueError("Source download redirected away from HTTPS")
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
        if sha256(temp) != expected:
            raise ValueError(f"Source archive hash mismatch: {name}")
        temp.replace(target)
        return target
    finally:
        temp.unlink(missing_ok=True)


def bundle(output, cache):
    if output.exists():
        raise FileExistsError(output)
    catalog_path = RECIPE / "video-library-sources.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog["pyav_version"] != "18.1.1":
        raise ValueError("Unexpected version for v0.3.0 Windows source catalog")
    entries = catalog["packages"]
    if len({e["filename"] for e in entries}) != len(entries):
        raise ValueError("Duplicate archive names")
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as workers:
        archives = list(workers.map(lambda e: fetch(e, cache), entries))
    files = [(f, f"archives/{f.name}") for f in archives]
    files += [(catalog_path, "video-library-sources.json"),
              (RECIPE / "THIRD-PARTY.txt", "THIRD-PARTY.txt"),
              (ROOT / "packaging/third-party/GPL-3.txt", "GPL-3.txt")]
    # Exclusive creation: never overwrite a previous release bundle. Delete only
    # the incomplete output created during this call.
    with output.open("xb") as raw:
        try:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode="w|") as tar:
                    for file, name in sorted(files, key=lambda pair: pair[1]):
                        info = tar.gettarinfo(str(file), arcname="mva-v0.3.0-sources/" + name)
                        info.uid = info.gid = info.mtime = 0
                        info.uname = info.gname = ""
                        info.mode = 0o644
                        with file.open("rb") as source:
                            tar.addfile(info, source)
        except BaseException:
            raw.close()
            output.unlink(missing_ok=True)
            raise
    print(f"{sha256(output)}  {output.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    bundle(args.output, args.cache)
