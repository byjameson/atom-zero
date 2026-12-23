"""Hidden tests for experts._json_safe huge-int JSON serialization.

Defect: _json_safe() returns True for every int, including integers beyond
Python's 4300-digit int-to-string limit. json.dumps() (and therefore
ExpertManifest.digest()/LocalRegistry.publish()) raises ValueError for those
values, so validate() accepts an unserializable manifest and publish() fails
mid-way with a raw ValueError after creating the target directory.
"""
from __future__ import annotations

import pytest

from atomzero.experts import (
    ExpertManifest, LocalRegistry, RegistryError, _json_safe, sha256_file)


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


def test_json_safe_rejects_huge_int():
    assert _json_safe(10 ** 5000) is False


def test_json_safe_rejects_negative_huge_int():
    assert _json_safe(-(10 ** 5000)) is False


def test_json_safe_rejects_nested_huge_int():
    assert _json_safe({"evals": [1, {"n": 10 ** 5000}]}) is False
    assert _json_safe((0, {"n": 10 ** 5000})) is False


def test_validate_reports_huge_int_in_evals(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, evals={"n": 10 ** 5000})
    errors = item.validate()
    assert any(error.startswith("evals") for error in errors)


def test_validate_reports_huge_int_in_hardware(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, hardware={"n": 10 ** 5000})
    errors = item.validate()
    assert any(error.startswith("hardware") for error in errors)


def test_validate_huge_int_does_not_stamp_invalid_manifest(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, evals={"n": 10 ** 5000})
    assert item.validate()
    assert item.created_at == ""


def test_publish_huge_int_manifest_rejected_without_side_effect(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    registry = LocalRegistry(tmp_path / "registry")
    item = _manifest(adapter, evals={"n": 10 ** 5000})
    with pytest.raises(RegistryError, match="JSON-serializable"):
        registry.publish(item, adapter)
    assert not (tmp_path / "registry" / "tr-legal-qa").exists()


def test_json_safe_respects_int_digit_limit_boundary():
    assert _json_safe(10 ** 4299) is True
    assert _json_safe(10 ** 4300) is False


def test_control_json_safe_accepts_serializable_values():
    values = [None, True, False, "", "text", 0, -7, 10 ** 100,
              0.5, -1.25, [1, "a", None],
              {"k": (1, 2, {"n": 3})}]
    assert all(_json_safe(value) for value in values)


def test_control_json_safe_rejects_non_json_values():
    for value in (float("inf"), float("-inf"), float("nan"),
                  {1: "int key"}, {1, 2}, object()):
        assert _json_safe(value) is False


def test_control_non_json_evals_still_rejected(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter, evals={"heldout": float("nan")})
    assert any(error.startswith("evals") for error in item.validate())
    with pytest.raises(ValueError):
        item.digest()


def test_control_normal_manifest_validates_digests_and_publishes(tmp_path):
    adapter = tmp_path / "adapter.safetensors"
    adapter.write_bytes(b"weights")
    item = _manifest(adapter)
    assert item.validate() == []
    digest = item.digest()
    assert len(digest) == 64
    registry = LocalRegistry(tmp_path / "registry")
    registry.publish(item, adapter)
    assert registry.verify("tr-legal-qa", "1.0.0")["ok"] is True
