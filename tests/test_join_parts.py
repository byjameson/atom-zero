"""The sharded checkpoint join must reproduce the original bytes."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

from scripts.join_parts import main as join_main


def test_join_parts_roundtrip(tmp_path: Path, monkeypatch) -> None:
    data = os.urandom(1000)
    source = tmp_path / "source.bin"
    source.write_bytes(data)
    parts_dir = tmp_path / "parts"
    parts_dir.mkdir()
    chunk = 300
    parts = []
    for index, start in enumerate(range(0, len(data), chunk)):
        name = f"model.pt.part{index:03d}"
        (parts_dir / name).write_bytes(data[start:start + chunk])
        parts.append({"name": name, "bytes": (parts_dir / name).stat().st_size})
    manifest = {
        "file": "model.pt",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "chunk_bytes": chunk,
        "parts": parts,
    }
    (parts_dir / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    out = tmp_path / "joined.bin"
    monkeypatch.setattr(
        sys, "argv",
        ["join_parts.py", "--parts-dir", str(parts_dir), "--out", str(out)])
    assert join_main() == 0
    assert out.read_bytes() == data
