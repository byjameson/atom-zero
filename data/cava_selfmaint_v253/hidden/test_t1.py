"""Hidden tests for ExpertManifest.validate hash newline acceptance."""
from __future__ import annotations

import json

import pytest

from atomzero.experts import ExpertManifest, LocalRegistry, RegistryError, sha256_file


def _manifest(adapter, **overrides):
    payload = {
        "name": "tr-legal-qa",
        "version": "1.0.0",
        "base": "byjameson/atom-zero-1.5b",
        "base_sha256": "a" * 64,
        "adapter_sha256": sha256_file(adapter),
        "license": "Apache-2.0",
        "data_statement": "public + consented; no PII",
        "evals": {"heldout": 0.61},
        "hardware": {"min_vram_gb": 6},
    }
    payload.update(overrides)
    return ExpertManifest(**payload)


@pytest.mark.parametrize("field", ["base_sha256", "adapter_sha256"])
def test_validate_rejects_trailing_newline_in_hash(tmp_path, field):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter)
    setattr(item, field, "a" * 64 + "\n")
    assert any(field in error for error in item.validate())


def test_validate_rejects_uppercase_hash_ending_with_newline(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, base_sha256="A" * 64 + "\n")
    assert item.validate()


def test_from_dict_manifest_with_newline_hash_fails_validation(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    payload = _manifest(adapter).to_dict()
    payload["base_sha256"] = "a" * 64 + "\n"
    again = ExpertManifest.from_dict(payload)
    assert any("base_sha256" in error for error in again.validate())


def test_registry_publish_rejects_newline_base_hash(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    item = _manifest(adapter, base_sha256="a" * 64 + "\n")
    with pytest.raises(RegistryError):
        registry.publish(item, adapter)
    assert not (tmp_path / "registry" / "tr-legal-qa").exists()


def test_registry_verify_reports_tampered_newline_hash(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    target = registry.publish(_manifest(adapter), adapter)
    payload = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    payload["base_sha256"] = "a" * 64 + "\n"
    tampered = ExpertManifest.from_dict(payload)
    (target / "manifest.json").write_text(
        json.dumps(tampered.to_dict()), encoding="utf-8")
    (target / "manifest.sha256").write_text(
        tampered.digest() + "\n", encoding="utf-8")
    result = registry.verify("tr-legal-qa", "1.0.0")
    assert result["ok"] is False
    assert any("base_sha256" in problem for problem in result["problems"])


def test_control_valid_manifest_still_publishes_and_verifies(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter)
    assert item.validate() == []
    registry = LocalRegistry(tmp_path / "registry")
    registry.publish(item, adapter)
    assert registry.verify("tr-legal-qa", "1.0.0")["ok"] is True


def test_control_short_and_nonhex_hashes_still_rejected(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    for value in ("a" * 63, "a" * 63 + "z"):
        item = _manifest(adapter, base_sha256=value)
        assert any("base_sha256" in error for error in item.validate())


def test_control_name_trailing_newline_still_rejected(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, name="tr-legal-qa\n")
    assert any("name" in error for error in item.validate())


def test_control_lowercased_uppercase_hash_still_accepted(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, base_sha256="A" * 64)
    assert item.validate() == []
