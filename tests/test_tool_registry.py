"""Tests for the persistent code-tool registry."""
from __future__ import annotations

import json

from atomzero.tool_registry import (
    ToolRegistry,
    ToolRegistryError,
    code_sha256,
)

CODE = "def add(a, b):\n    return a + b\n"


def entry(**overrides):
    data = {
        "name": "add_tool",
        "version": 1,
        "description": "add two integers",
        "code": CODE,
        "triggers": ["add"],
        "tests": {"public": [{"args": [1, 2], "expected": 3}]},
        "provenance": {"model": "test", "attempts": 1},
        "status": "accepted",
    }
    data.update(overrides)
    return data


def test_save_and_load_roundtrip(tmp_path):
    registry = ToolRegistry(directory=str(tmp_path))
    path = registry.save(entry())
    assert path.is_file()
    loaded = ToolRegistry.from_dir(tmp_path)
    tool = loaded.get("add_tool")
    assert tool is not None
    assert tool["code_sha256"] == code_sha256(CODE)
    assert tool["status"] == "accepted"


def test_hash_mismatch_is_rejected(tmp_path):
    data = entry(code_sha256="0" * 64)
    (tmp_path / "add_tool.json").write_text(json.dumps(data), encoding="utf-8")
    try:
        ToolRegistry.from_dir(tmp_path)
    except ToolRegistryError as exc:
        assert "hash mismatch" in str(exc)
    else:
        raise AssertionError("hash mismatch was accepted")


def test_invalid_name_is_rejected(tmp_path):
    (tmp_path / "bad.json").write_text(
        json.dumps(entry(name="bad name")), encoding="utf-8")
    try:
        ToolRegistry.from_dir(tmp_path)
    except ToolRegistryError as exc:
        assert "invalid name" in str(exc)
    else:
        raise AssertionError("invalid name was accepted")


def test_save_validates_before_writing(tmp_path):
    import pytest

    from atomzero.tool_registry import ToolRegistry, ToolRegistryError

    registry = ToolRegistry(directory=str(tmp_path / "reg"))
    with pytest.raises(ToolRegistryError):
        registry.save({"name": "../evil", "code": "x = 1"})
    assert not (tmp_path / "evil.json").exists()
    registry.save({"name": "ok", "code": "x = 1", "status": "accepted"})
    with pytest.raises(ToolRegistryError):
        registry.save({"name": "ok", "code": "x = 2", "status": "pending"})
    assert ToolRegistry.from_dir(
        str(tmp_path / "reg")).get("ok")["code"] == "x = 1"


def test_save_normalizes_the_name(tmp_path):
    from atomzero.tool_registry import ToolRegistry

    registry = ToolRegistry(directory=str(tmp_path / "reg"))
    registry.save({"name": " ok ", "code": "x = 1"})
    registry.save({"name": "ok", "code": "x = 2"})
    assert sorted(p.name for p in (tmp_path / "reg").glob("*.json")) == [
        "ok.json"]
    assert ToolRegistry.from_dir(
        str(tmp_path / "reg")).get("ok")["code"] == "x = 2"


def test_invalid_code_and_triggers_are_rejected(tmp_path):
    import json

    import pytest

    from atomzero.tool_registry import ToolRegistry, ToolRegistryError

    (tmp_path / "t.json").write_text(
        json.dumps({"name": "t", "code": None}), encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(str(tmp_path))
    (tmp_path / "t.json").write_text(
        json.dumps({"name": "t", "code": "x", "triggers": "deploy"}),
        encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(str(tmp_path))


"""Hidden tests for tool_registry._validate_entry name/version validation."""

import pytest

from atomzero.tool_registry import ToolRegistry, ToolRegistryError


def _v220_write_entry(tmp_path, overrides=None, filename="entry.json"):
    import json

    data = {"name": "valid_tool", "code": "value = 1\n"}
    if overrides:
        data.update(overrides)
    path = tmp_path / filename
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize("bad_name", [123, True, False, 0])
def test_from_dir_rejects_non_string_names(tmp_path, bad_name):
    _v220_write_entry(tmp_path, {"name": bad_name})
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


@pytest.mark.parametrize(
    "bad_version", [None, "x", True, False, 1.5, 3.0, "2"])
def test_from_dir_rejects_non_integer_versions(tmp_path, bad_version):
    _v220_write_entry(tmp_path, {"version": bad_version})
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_control_valid_entries_and_defaults_load(tmp_path):
    _v220_write_entry(tmp_path, {
        "name": " ok_tool ", "version": 2, "status": "rejected"}, "a.json")
    _v220_write_entry(tmp_path, {"name": "default_tool"}, "b.json")
    registry = ToolRegistry.from_dir(tmp_path)
    assert registry.get("ok_tool")["version"] == 2
    assert registry.get("ok_tool")["status"] == "rejected"
    assert registry.get("default_tool")["version"] == 1
    assert registry.get("default_tool")["status"] == "accepted"


def test_control_invalid_string_names_still_rejected(tmp_path):
    for index, name in enumerate(("", "   ", "bad name", "bad.name",
                                  "x" * 65)):
        folder = tmp_path / f"bad_name_{index}"
        folder.mkdir()
        _v220_write_entry(folder, {"name": name})
        with pytest.raises(ToolRegistryError):
            ToolRegistry.from_dir(folder)


def test_control_status_triggers_code_and_hash_validation_unchanged(tmp_path):
    cases = [
        {"status": "pending"},
        {"triggers": "deploy"},
        {"code": None},
        {"code_sha256": "0" * 64},
    ]
    for index, overrides in enumerate(cases):
        folder = tmp_path / f"bad_case_{index}"
        folder.mkdir()
        _v220_write_entry(folder, overrides)
        with pytest.raises(ToolRegistryError):
            ToolRegistry.from_dir(folder)


def test_control_malformed_json_and_non_object_entry_rejected(tmp_path):
    import json

    path = tmp_path / "entry.json"
    path.write_text("not-json", encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)
    path.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)
