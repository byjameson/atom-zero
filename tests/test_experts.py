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


def test_manifest_from_dict_rejects_malformed_payloads() -> None:
    with pytest.raises(TypeError):
        ExpertManifest.from_dict(["not", "an", "object"])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="missing required"):
        ExpertManifest.from_dict({"name": "tr-legal-qa"})


def test_manifest_digest_is_canonical_and_ignores_signature(
        tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = manifest(adapter)
    first = item.digest()
    item.evals = {"safety": "pass", "heldout": 0.61}
    item.signature = "f" * 64
    assert item.digest() == first


def test_manifest_rejects_non_json_evals(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = manifest(adapter, evals={"heldout": float("nan")})
    assert any(error.startswith("evals") for error in item.validate())
    with pytest.raises(ValueError):
        item.digest()


def test_registry_rejects_unsafe_path_components(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    item = manifest(adapter, version="../../escape")
    assert any("version" in error for error in item.validate())
    with pytest.raises(RegistryError):
        registry.publish(item, adapter)
    with pytest.raises(RegistryError):
        registry.get("../escape", "1.0.0")
    with pytest.raises(RegistryError):
        registry.get("tr-legal-qa", "..")
    assert not (tmp_path / "escape").exists()


def test_get_rejects_manifest_with_missing_fields(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(manifest(adapter), adapter)
    payload = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    del payload["base_sha256"]
    (target / "manifest.json").write_text(
        json.dumps(payload), encoding="utf-8")
    with pytest.raises(RegistryError, match="missing required"):
        registry.get("tr-legal-qa", "1.0.0")


def test_list_reports_malformed_manifest_without_crashing(
        tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(manifest(adapter), adapter)
    (target / "manifest.json").write_text("{not json", encoding="utf-8")
    rows = registry.list()
    assert len(rows) == 1
    assert rows[0]["error"] == "malformed manifest"
    assert rows[0]["name"] == "tr-legal-qa"
    with pytest.raises(RegistryError, match="invalid manifest"):
        registry.get("tr-legal-qa", "1.0.0")


def test_verify_detects_tampered_manifest_digest(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(manifest(adapter), adapter)
    payload = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    payload["license"] = "GPL-3.0"
    (target / "manifest.json").write_text(
        json.dumps(payload), encoding="utf-8")
    result = registry.verify("tr-legal-qa", "1.0.0")
    assert not result["ok"]
    assert "manifest digest mismatch" in result["problems"]


def test_verify_checks_manifest_name_binding(tmp_path: Path) -> None:
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(manifest(adapter), adapter)
    payload = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    payload["name"] = "other-expert"
    tampered = ExpertManifest.from_dict(payload)
    (target / "manifest.json").write_text(
        json.dumps(tampered.to_dict()), encoding="utf-8")
    (target / "manifest.sha256").write_text(
        tampered.digest() + "\n", encoding="utf-8")
    result = registry.verify("tr-legal-qa", "1.0.0")
    assert not result["ok"]
    assert "manifest name mismatch" in result["problems"]


def test_validate_does_not_mutate_an_invalid_manifest():
    from atomzero.experts import ExpertManifest

    manifest = ExpertManifest(name="Bad Name", version="1.0", base="b",
                              base_sha256="a" * 64, adapter_sha256="b" * 64,
                              license="mit", data_statement="d")
    assert manifest.validate()
    assert manifest.created_at == ""


def test_name_rejects_a_trailing_newline():
    from atomzero.experts import ExpertManifest

    manifest = ExpertManifest(name="ab\n", version="1.0", base="b",
                              base_sha256="a" * 64, adapter_sha256="b" * 64,
                              license="mit", data_statement="d")
    assert manifest.validate() == ["name must be a lowercase slug"]


def test_publish_wraps_os_errors_and_replaces_on_overwrite(tmp_path):
    import pytest

    from atomzero.experts import (
        ExpertManifest, LocalRegistry, RegistryError, sha256_file)

    adapter = tmp_path / "adapter.bin"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "reg")
    manifest = ExpertManifest(
        name="exp", version="1.0", base="b", base_sha256="a" * 64,
        adapter_sha256=sha256_file(adapter), license="mit", data_statement="d")
    target = registry.publish(manifest, adapter)
    replaced = ExpertManifest(
        name="exp", version="1.0", base="b", base_sha256="a" * 64,
        adapter_sha256=sha256_file(adapter), license="apache",
        data_statement="d")
    registry.publish(replaced, adapter, overwrite=True)
    assert registry.get("exp", "1.0").license == "apache"
    shutil_target = registry._dir("exp", "1.0")
    import shutil

    shutil.rmtree(shutil_target)
    shutil_target.write_text("x", encoding="utf-8")
    with pytest.raises(RegistryError):
        registry.publish(replaced, adapter, overwrite=True)


def test_list_keeps_the_directory_identity(tmp_path):
    from atomzero.experts import ExpertManifest, LocalRegistry, sha256_file

    adapter = tmp_path / "adapter.bin"
    adapter.write_bytes(b"w")
    registry = LocalRegistry(tmp_path / "reg")
    manifest = ExpertManifest(
        name="exp", version="1.0", base="b", base_sha256="a" * 64,
        adapter_sha256=sha256_file(adapter), license="mit", data_statement="d")
    target = registry.publish(manifest, adapter)
    (target / "manifest.json").write_text("{}", encoding="utf-8")
    row = registry.list()[0]
    assert (row["name"], row["version"]) == ("exp", "1.0")
