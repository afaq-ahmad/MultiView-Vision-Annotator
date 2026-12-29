from pathlib import Path
import importlib.util
import json

import pytest

MODULE = Path(__file__).resolve().parents[1] / "scripts/verify_windows_release.py"
spec = importlib.util.spec_from_file_location("verify_windows_release", MODULE)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


def test_verified_installer_and_checksum(tmp_path):
    setup = tmp_path / "test.exe"
    setup.write_bytes(b"fake-installer-for-test")
    meta = {"filename": setup.name, "size_bytes": setup.stat().st_size, "sha256": verify.digest(setup)}
    metadata = tmp_path / "release.json"
    metadata.write_text(json.dumps(meta))
    checksum = tmp_path / "SHA256SUMS.txt"
    assert verify.main([str(setup), "--metadata", str(metadata), "--write-checksum", str(checksum)]) == 0
    assert checksum.read_text() == f"{meta['sha256']}  test.exe\n"
    assert verify.main([str(setup), "--metadata", str(metadata), "--write-checksum", str(checksum)]) == 1
    setup.write_bytes(b"bad!-installer-for-test")
    with pytest.raises(ValueError):
        verify.verify_installer(setup, meta)


def test_payload_verification_and_mutation(tmp_path):
    payload = tmp_path / "payload"
    payload.mkdir()
    file = payload / "app.txt"
    file.write_text("original")
    man = payload / "build-manifest.json"
    manifest = {"app_version": "0.3.0", "source_commit": "abc", "files": {"app.txt": verify.digest(file)}}
    man.write_text(json.dumps(manifest))
    meta = {"version": "0.3.0", "source_commit": "abc", "build_manifest_sha256": verify.digest(man)}
    assert verify.verify_payload(payload, meta) == 1
    file.write_text("modified")
    with pytest.raises(ValueError):
        verify.verify_payload(payload, meta)
    manifest["files"]["../outside.txt"] = "0" * 64
    man.write_text(json.dumps(manifest))
    meta["build_manifest_sha256"] = verify.digest(man)
    with pytest.raises(ValueError):
        verify.verify_payload(payload, meta)


def test_reject_untrusted_manifest_even_if_files_match(tmp_path):
    man = tmp_path / "build-manifest.json"
    man.write_text(json.dumps({"files": {}}))
    with pytest.raises(ValueError):
        verify.verify_payload(tmp_path, {"build_manifest_sha256": "0" * 64})
