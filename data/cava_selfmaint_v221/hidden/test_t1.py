"""Hidden tests for tool_registry._validate_entry name/version validation."""
from __future__ import annotations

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
