from __future__ import annotations

import hashlib
import json
import sys

from research.write_release_manifest import main


def test_manifest_has_bytes_and_sha256(tmp_path, monkeypatch):
    stage = tmp_path / "stage"
    stage.mkdir()
    (stage / "model.pt").write_bytes(b"weights")
    (stage / "config.json").write_text("{}", encoding="utf-8")
    (stage / "README.md").write_text("card", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "write_release_manifest.py", "--stage", str(stage),
        "--version", "4.2.0",
    ])
    assert main() == 0
    manifest = json.loads(
        (stage / "release_manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == "4.2.0"
    assert manifest["bytes"] == 7 + 2 + 4
    expected = hashlib.sha256(b"weights").hexdigest()
    assert manifest["files"]["model.pt"]["sha256"] == expected
    assert "release_manifest.json" not in manifest["files"]
