from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from atomzero.experts import (ExpertManifest, LocalRegistry, RegistryError,
                              sha256_file)


def manifest(adapter: Path, **overrides) -> ExpertManifest:
    payload = {
        "name": "tr-legal-qa",
        "version": "1.0.0",
        "base": "byjameson/atom-zero-1.5b",
        "base_sha256": "a" * 64,
        "adapter_sha256": sha256_file(adapter),
        "license": "Apache-2.0",
        "data_statement": "public + consented; no PII",
        "evals": {"heldout": 0.61, "safety": "pass"},
        "hardware": {"min_vram_gb": 6},
        "author": "byjameson",
    }
    payload.update(overrides)
    return ExpertManifest(**payload)


def test_manifest_validate_and_roundtrip(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = manifest(adapter)
    assert item.validate() == []
    again = ExpertManifest.from_dict(json.loads(json.dumps(item.to_dict())))
    assert again.name == item.name
    assert again.digest() == item.digest()


def test_manifest_rejects_bad_hash(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = manifest(adapter, adapter_sha256="nope")
    assert item.validate()


def test_publish_and_verify(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(manifest(adapter), adapter)
    assert (target / "adapter.safetensors").is_file()
    assert registry.verify("tr-legal-qa", "1.0.0")["ok"]
    assert registry.list()[0]["name"] == "tr-legal-qa"


def test_verify_detects_tamper(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(manifest(adapter), adapter)
    (target / "adapter.safetensors").write_bytes(b"tampered")
    result = registry.verify("tr-legal-qa", "1.0.0")
    assert not result["ok"]
    assert "adapter hash mismatch" in result["problems"]


def test_publish_hash_mismatch_is_rejected(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    item = manifest(adapter, adapter_sha256="0" * 64)
    with pytest.raises(RegistryError):
        registry.publish(item, adapter)


def test_duplicate_publish_requires_overwrite(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    item = manifest(adapter)
    registry.publish(item, adapter)
    with pytest.raises(RegistryError):
        registry.publish(item, adapter)
    registry.publish(item, adapter, overwrite=True)
