"""Hidden audit86 tests: tool_registry provenance type validation."""
import json

import pytest

from atomzero.tool_registry import ToolRegistry, ToolRegistryError


def _entry(**extra):
    entry = {
        "name": "demo_tool",
        "description": "demo tool",
        "code": "def run(x):\n    return x\n",
    }
    entry.update(extra)
    return entry


def _write_entry(tmp_path, entry):
    (tmp_path / "demo_tool.json").write_text(
        json.dumps(entry), encoding="utf-8")


def test_from_dir_rejects_string_provenance(tmp_path):
    _write_entry(tmp_path, _entry(provenance="abc"))
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_rejects_zero_provenance(tmp_path):
    _write_entry(tmp_path, _entry(provenance=0))
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_rejects_empty_list_provenance(tmp_path):
    _write_entry(tmp_path, _entry(provenance=[]))
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_rejects_empty_string_provenance(tmp_path):
    _write_entry(tmp_path, _entry(provenance=""))
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_rejects_false_provenance(tmp_path):
    _write_entry(tmp_path, _entry(provenance=False))
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_rejects_list_provenance(tmp_path):
    _write_entry(tmp_path, _entry(provenance=["bad"]))
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_save_rejects_list_provenance(tmp_path):
    registry = ToolRegistry([], directory=str(tmp_path / "tools"))
    with pytest.raises(ToolRegistryError):
        registry.save(_entry(provenance=["bad"]))


def test_save_rejects_string_provenance(tmp_path):
    registry = ToolRegistry([], directory=str(tmp_path / "tools"))
    with pytest.raises(ToolRegistryError):
        registry.save(_entry(provenance="abc"))


def test_save_rejects_zero_provenance(tmp_path):
    registry = ToolRegistry([], directory=str(tmp_path / "tools"))
    with pytest.raises(ToolRegistryError):
        registry.save(_entry(provenance=0))


def test_omitted_provenance_defaults_to_empty_dict(tmp_path):
    registry = ToolRegistry([], directory=str(tmp_path / "tools"))
    registry.save(_entry())
    loaded = ToolRegistry.from_dir(tmp_path / "tools")
    assert loaded.get("demo_tool")["provenance"] == {}


def test_none_provenance_defaults_to_empty_dict(tmp_path):
    registry = ToolRegistry([], directory=str(tmp_path / "tools"))
    registry.save(_entry(provenance=None))
    loaded = ToolRegistry.from_dir(tmp_path / "tools")
    assert loaded.get("demo_tool")["provenance"] == {}


def test_valid_dict_provenance_roundtrips(tmp_path):
    registry = ToolRegistry([], directory=str(tmp_path / "tools"))
    registry.save(_entry(provenance={"source": "unit", "nested": {"n": 1}}))
    loaded = ToolRegistry.from_dir(tmp_path / "tools")
    assert loaded.get("demo_tool")["provenance"] == {
        "source": "unit", "nested": {"n": 1}}
