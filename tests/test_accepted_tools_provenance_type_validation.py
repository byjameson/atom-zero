"""Hidden tests for accepted_tools._compile provenance validation.

Defect: _compile stores provenance with dict(item.get("provenance") or {}).
A non-mapping provenance leaks raw TypeError/ValueError instead of
AcceptedToolError, and a falsey non-mapping such as [] or "" is silently
accepted as an empty mapping instead of being rejected.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.accepted_tools import (
    AcceptedToolError,
    _compile,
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


def _write(tmp_path, item):
    path = tmp_path / "tools.json"
    path.write_text(json.dumps({"tools": [item]}), encoding="utf-8")
    return path


def test_compile_rejects_list_provenance():
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance=["not", "a", "mapping"]))


def test_compile_rejects_string_provenance():
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance="not-a-mapping"))


def test_compile_rejects_integer_provenance():
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance=123))


def test_compile_rejects_bool_provenance():
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance=True))


def test_compile_rejects_empty_list_provenance():
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance=[]))
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance=0))
    with pytest.raises(AcceptedToolError):
        _compile(_entry(provenance=""))


def test_load_tools_rejects_list_provenance(tmp_path):
    path = _write(tmp_path, _entry(provenance=["bad"]))
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_load_tools_rejects_empty_list_provenance(tmp_path):
    path = _write(tmp_path, _entry(provenance=[]))
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_control_valid_provenance_is_copied():
    provenance = {"stage": "test", "attempts": 2}
    tool = _compile(_entry(provenance=provenance))
    assert tool["provenance"] == {"stage": "test", "attempts": 2}
    assert tool["provenance"] is not provenance


def test_control_missing_none_and_empty_dict_provenance_allowed():
    item = _entry()
    item.pop("provenance")
    assert _compile(item)["provenance"] == {}
    assert _compile(_entry(provenance=None))["provenance"] == {}
    assert _compile(_entry(provenance={}))["provenance"] == {}


def test_control_bundled_tools_load_and_route():
    tools = load_tools()
    assert "add_minutes" in tools
    routed = route_accepted_tool(
        "What time is 23:50 plus 20 minutes? End with 'Answer: HH:MM'.")
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 00:10"


def test_control_existing_validation_unchanged(tmp_path):
    with pytest.raises(AcceptedToolError, match="version"):
        _compile(_entry(version=True))
    with pytest.raises(AcceptedToolError, match="code hash mismatch"):
        _compile(_entry(code_sha256="0" * 64))
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"tools": "not-a-list"}), encoding="utf-8")
    with pytest.raises(AcceptedToolError):
        load_tools(path)
