"""Stable hash of a LoRA adapter bundle (weights + config)."""
from __future__ import annotations

import hashlib
from pathlib import Path

FILES = ("adapter_model.safetensors", "adapter_config.json")


def adapter_bundle_sha256(directory: str | Path) -> str | None:
    folder = Path(directory)
    paths = [folder / name for name in FILES]
    if not all(path.is_file() for path in paths):
        return None
    digest = hashlib.sha256()
    for name, path in zip(FILES, paths):
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()
