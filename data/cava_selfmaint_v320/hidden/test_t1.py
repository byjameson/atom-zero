"""Hidden tests for ToolRegistry.from_dir decode-error wrapping.

Defect: from_dir catches (OSError, json.JSONDecodeError) around
path.read_text(encoding="utf-8-sig"), so a registry entry containing invalid
UTF-8 bytes leaks a raw UnicodeDecodeError instead of ToolRegistryError.
"""
from __future__ import annotations

import json

import pytest

from atomzero.tool_registry import ToolRegistry, ToolRegistryError


def _write_bytes(tmp_path, name, data):
    path = tmp_path / name
    path.write_bytes(data)
    return path


def _valid_entry(name="valid_tool", code="value = 1\n"):
    return {"name": name, "code": code}


def test_from_dir_wraps_invalid_utf8_byte(tmp_path):
    _write_bytes(tmp_path, "bad.json", b'{"name": "x", "code": "\xff"}')
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_wraps_truncated_multibyte_sequence(tmp_path):
    _write_bytes(tmp_path, "bad.json", b'{"name": "x", "code": "\xc3"}')
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_wraps_invalid_utf8_in_name(tmp_path):
    _write_bytes(tmp_path, "bad.json", b'{"name": "bad\xff", "code": "x"}')
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_wraps_invalid_utf8_with_valid_sibling(tmp_path):
    (tmp_path / "a.json").write_text(
        json.dumps(_valid_entry("good_tool")), encoding="utf-8")
    _write_bytes(tmp_path, "b.json", b'{"name": "bad", "code": "\x80"}')
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_from_dir_decode_error_mentions_filename(tmp_path):
    _write_bytes(tmp_path, "broken_utf8.json",
                 b'{"name": "x", "code": "\xff"}')
    with pytest.raises(ToolRegistryError) as excinfo:
        ToolRegistry.from_dir(tmp_path)
    assert "broken_utf8.json" in str(excinfo.value)


def test_from_dir_wraps_lone_surrogate_bytes(tmp_path):
    _write_bytes(tmp_path, "bad.json", b'{"name": "x", "code": "\xed\xa0\x80"}')
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_control_valid_bom_json_loads(tmp_path):
    path = tmp_path / "entry.json"
    path.write_text(json.dumps(_valid_entry("bom_tool")),
                    encoding="utf-8-sig")
    registry = ToolRegistry.from_dir(tmp_path)
    assert registry.get("bom_tool")["code"] == "value = 1\n"


def test_control_valid_non_ascii_utf8_loads(tmp_path):
    path = tmp_path / "entry.json"
    entry = _valid_entry("unicode_tool")
    entry["description"] = "Türkçe açıklama"
    path.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
    registry = ToolRegistry.from_dir(tmp_path)
    tool = registry.get("unicode_tool")
    assert tool["description"] == "Türkçe açıklama"


def test_control_malformed_json_is_tool_registry_error(tmp_path):
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_control_non_object_json_is_tool_registry_error(tmp_path):
    (tmp_path / "bad.json").write_text('["not", "an", "object"]',
                                       encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_control_missing_directory_returns_empty(tmp_path):
    registry = ToolRegistry.from_dir(tmp_path / "missing")
    assert registry.list() == []


def test_control_file_path_is_rejected(tmp_path):
    path = tmp_path / "entry.json"
    path.write_text(json.dumps(_valid_entry()), encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(path)


def test_control_duplicate_names_are_rejected(tmp_path):
    (tmp_path / "a.json").write_text(
        json.dumps(_valid_entry("dup_tool")), encoding="utf-8")
    (tmp_path / "b.json").write_text(
        json.dumps(_valid_entry("dup_tool", "value = 2\n")),
        encoding="utf-8")
    with pytest.raises(ToolRegistryError):
        ToolRegistry.from_dir(tmp_path)


def test_control_save_then_from_dir_roundtrip(tmp_path):
    registry = ToolRegistry(directory=str(tmp_path))
    registry.save(_valid_entry("saved_tool"))
    loaded = ToolRegistry.from_dir(tmp_path)
    assert loaded.get("saved_tool")["code"] == "value = 1\n"


def test_control_hash_mismatch_is_still_rejected(tmp_path):
    entry = _valid_entry("hash_tool")
    entry["code_sha256"] = "0" * 64
    (tmp_path / "entry.json").write_text(json.dumps(entry), encoding="utf-8")
    with pytest.raises(ToolRegistryError, match="hash mismatch"):
        ToolRegistry.from_dir(tmp_path)
