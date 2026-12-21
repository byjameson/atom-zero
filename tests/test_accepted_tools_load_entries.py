"""Hidden tests for accepted_tools.load_tools malformed payloads."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.accepted_tools import (
    AcceptedToolError,
    load_tools,
    route_accepted_tool,
)
from atomzero.tool_registry import code_sha256

CODE = "def answer():\n    return 7\n"


def _entry(**overrides):
    item = {
        "name": "seven",
        "function": "answer",
        "version": 1,
        "code": CODE,
        "code_sha256": code_sha256(CODE),
        "provenance": {"source": "hidden"},
    }
    item.update(overrides)
    return item


def _write(tmp_path: Path, payload) -> Path:
    path = tmp_path / "tools.json"
    path.write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_load_tools_rejects_non_list_tools_string(tmp_path):
    path = _write(tmp_path, {"tools": "not-a-list"})
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_load_tools_rejects_null_tools(tmp_path):
    path = _write(tmp_path, {"tools": None})
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_load_tools_rejects_empty_mapping_tools(tmp_path):
    path = _write(tmp_path, {"tools": {}})
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_load_tools_rejects_nonempty_mapping_tools(tmp_path):
    path = _write(tmp_path, {"tools": {"answer": _entry()}})
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_load_tools_rejects_non_object_tool_entry(tmp_path):
    path = _write(tmp_path, {"tools": [1]})
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_load_tools_rejects_mixed_valid_and_invalid_entry(tmp_path):
    path = _write(tmp_path, {"tools": [_entry(), "corrupt"]})
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_control_valid_temp_package_loads_and_executes(tmp_path):
    path = _write(tmp_path, {"tools": [_entry()]})
    tools = load_tools(path)
    assert list(tools) == ["answer"]
    assert tools["answer"]["version"] == 1
    assert tools["answer"]["fn"]() == 7


def test_control_empty_tools_list_is_empty_registry(tmp_path):
    path = _write(tmp_path, {"tools": []})
    assert load_tools(path) == {}


def test_control_bundled_tools_load_and_route():
    tools = load_tools()
    assert "add_minutes" in tools and "weekday_of" in tools
    routed = route_accepted_tool(
        "What time is 23:50 plus 20 minutes? End with 'Answer: HH:MM'.")
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 00:10"


def test_control_duplicate_function_still_rejected(tmp_path):
    path = _write(tmp_path, {"tools": [_entry(), _entry(name="seven-b")]})
    with pytest.raises(AcceptedToolError, match="duplicate tool"):
        load_tools(path)


def test_control_tampered_hash_still_rejected(tmp_path):
    path = _write(tmp_path, {"tools": [_entry(code_sha256="0" * 64)]})
    with pytest.raises(AcceptedToolError, match="code hash mismatch"):
        load_tools(path)


def test_control_missing_required_field_still_rejected(tmp_path):
    path = _write(
        tmp_path, {"tools": [{"name": "seven", "function": "answer"}]})
    with pytest.raises(AcceptedToolError, match="required"):
        load_tools(path)


def test_control_non_object_payload_still_rejected(tmp_path):
    path = _write(tmp_path, [1, 2])
    with pytest.raises(AcceptedToolError, match="JSON object"):
        load_tools(path)
