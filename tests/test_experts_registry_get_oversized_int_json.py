"""Hidden audit60 tests 4/4: LocalRegistry.get handles JSON parse ValueError.

Target: atomzero/experts.py::LocalRegistry.get() (also reached by verify()).
The manifest JSON is parsed with json.loads inside except (OSError,
UnicodeDecodeError, json.JSONDecodeError). A manifest file containing a valid
JSON integer with more than Python's 4300-digit conversion limit makes
json.loads raise a plain ValueError (not JSONDecodeError), which escapes get()
and verify() raw instead of the documented RegistryError, while list() already
reports the same file as a malformed manifest row. get()/verify() must raise
RegistryError for that manifest too, while valid manifests and the existing
malformed-JSON/schema errors stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import hashlib
import json

import pytest

from atomzero.experts import (
    ExpertManifest,
    LocalRegistry,
    RegistryError,
    sha256_file,
)


ADAPTER_BYTES = b"adapter weights"
ADAPTER_SHA = hashlib.sha256(ADAPTER_BYTES).hexdigest()


def _payload(**overrides):
    data = {
        "name": "demo", "version": "1.0", "base": "base-model",
        "base_sha256": "a" * 64, "adapter_sha256": ADAPTER_SHA,
        "license": "mit", "data_statement": "synthetic test",
    }
    data.update(overrides)
    return data


def _write_raw_manifest(root, text, name="demo", version="1.0"):
    directory = root / name / version
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "adapter.safetensors").write_bytes(ADAPTER_BYTES)
    (directory / "manifest.json").write_text(text, encoding="utf-8")
    return directory


def _write_manifest(root, payload=None, name="demo", version="1.0"):
    return _write_raw_manifest(
        root, json.dumps(payload or _payload()), name=name, version=version)


def _huge_manifest_text(field="evals"):
    huge = "9" * 5000
    if field == "evals":
        return (
            '{"name": "demo", "version": "1.0", "base": "base-model", '
            '"base_sha256": "' + "a" * 64 + '", "adapter_sha256": "'
            + ADAPTER_SHA + '", "license": "mit", '
            '"data_statement": "synthetic test", "evals": {"n": '
            + huge + '}}'
        )
    if field == "hardware":
        return (
            '{"name": "demo", "version": "1.0", "base": "base-model", '
            '"base_sha256": "' + "a" * 64 + '", "adapter_sha256": "'
            + ADAPTER_SHA + '", "license": "mit", '
            '"data_statement": "synthetic test", "hardware": {"vram": '
            + huge + '}}'
        )
    if field == "negative":
        return (
            '{"name": "demo", "version": "1.0", "base": "base-model", '
            '"base_sha256": "' + "a" * 64 + '", "adapter_sha256": "'
            + ADAPTER_SHA + '", "license": "mit", '
            '"data_statement": "synthetic test", "evals": {"n": -'
            + huge + '}}'
        )
    return (
        '{"name": "demo", "version": "1.0", "base": "base-model", '
        '"base_sha256": "' + "a" * 64 + '", "adapter_sha256": "'
        + ADAPTER_SHA + '", "license": "mit", '
        '"data_statement": "synthetic test", "extra": ' + huge + '}'
    )


# ---------------------------------------------------------------- defects

def test_defect_get_huge_int_in_evals_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, _huge_manifest_text("evals"))
    with pytest.raises(RegistryError, match="invalid manifest|manifest"):
        registry.get("demo", "1.0")


def test_defect_get_huge_int_in_hardware_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, _huge_manifest_text("hardware"))
    with pytest.raises(RegistryError, match="invalid manifest|manifest"):
        registry.get("demo", "1.0")


def test_defect_get_negative_huge_int_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, _huge_manifest_text("negative"))
    with pytest.raises(RegistryError, match="invalid manifest|manifest"):
        registry.get("demo", "1.0")


def test_defect_get_huge_int_in_unknown_field_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, _huge_manifest_text("extra"))
    with pytest.raises(RegistryError, match="invalid manifest|manifest"):
        registry.get("demo", "1.0")


def test_defect_verify_huge_int_manifest_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, _huge_manifest_text("evals"))
    with pytest.raises(RegistryError, match="invalid manifest|manifest"):
        registry.verify("demo", "1.0")


def test_defect_list_and_get_agree_on_huge_int_manifest(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, _huge_manifest_text("evals"))
    rows = registry.list()
    assert len(rows) == 1
    assert rows[0]["error"] == "malformed manifest"
    with pytest.raises(RegistryError):
        registry.get("demo", "1.0")


# ---------------------------------------------------------------- controls

def test_control_publish_get_and_verify_valid_manifest(tmp_path):
    registry = LocalRegistry(tmp_path)
    adapter = tmp_path / "adapter.bin"
    adapter.write_bytes(ADAPTER_BYTES)
    manifest = ExpertManifest(
        name="demo", version="1.0", base="base-model",
        base_sha256="a" * 64, adapter_sha256=sha256_file(adapter),
        license="mit", data_statement="synthetic test",
        evals={"accuracy": 0.5}, hardware={"vram_gb": 8},
    )
    registry.publish(manifest, adapter)
    loaded = registry.get("demo", "1.0")
    assert loaded.name == "demo"
    assert loaded.version == "1.0"
    assert loaded.evals == {"accuracy": 0.5}
    result = registry.verify("demo", "1.0")
    assert result["ok"] is True
    assert result["problems"] == []
    rows = registry.list()
    assert rows == [{
        "name": "demo", "version": "1.0", "license": "mit",
        "path": str(tmp_path / "demo" / "1.0")}]


def test_control_moderately_large_int_manifest_is_accepted(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_manifest(tmp_path, _payload(evals={"n": 10 ** 50}))
    loaded = registry.get("demo", "1.0")
    assert loaded.evals == {"n": 10 ** 50}


def test_control_malformed_json_syntax_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    _write_raw_manifest(tmp_path, "{not json")
    with pytest.raises(RegistryError, match="invalid manifest"):
        registry.get("demo", "1.0")


def test_control_non_object_json_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    for index, raw in enumerate(("[]", '"text"', "5", "null")):
        name = f"demo{index}"
        _write_raw_manifest(tmp_path, raw, name=name, version="1.0")
        with pytest.raises(RegistryError, match="invalid manifest"):
            registry.get(name, "1.0")


def test_control_invalid_utf8_manifest_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    directory = tmp_path / "demo" / "1.0"
    directory.mkdir(parents=True)
    (directory / "adapter.safetensors").write_bytes(ADAPTER_BYTES)
    (directory / "manifest.json").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(RegistryError, match="invalid manifest"):
        registry.get("demo", "1.0")


def test_control_invalid_manifest_schema_is_registry_error(tmp_path):
    registry = LocalRegistry(tmp_path)
    missing = _payload()
    del missing["license"]
    _write_manifest(tmp_path, missing, name="demo")
    with pytest.raises(RegistryError, match="invalid manifest|missing"):
        registry.get("demo", "1.0")
    missing = _payload()
    del missing["name"]
    _write_manifest(tmp_path, missing, name="other")
    with pytest.raises(RegistryError, match="invalid manifest|missing"):
        registry.get("other", "1.0")


def test_control_missing_manifest_and_invalid_names_unchanged(tmp_path):
    registry = LocalRegistry(tmp_path)
    with pytest.raises(RegistryError, match="not found"):
        registry.get("demo", "1.0")
    with pytest.raises(RegistryError):
        registry.get("../escape", "1.0")
    with pytest.raises(RegistryError):
        registry.get("demo", "bad/version")
