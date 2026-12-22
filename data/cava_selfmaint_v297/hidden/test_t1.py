"""Hidden tests for accepted_tools._compile version validation.

Defect: _compile converts item["version"] with bare int(), so fractional,
boolean and string versions are silently coerced (1.5 -> 1, True -> 1,
"2" -> 2) and malformed versions (None, "abc", inf) leak raw TypeError,
ValueError or OverflowError from load_tools instead of AcceptedToolError.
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


def _write(tmp_path: Path, version) -> Path:
    path = tmp_path / "tools.json"
    path.write_text(
        json.dumps({"tools": [_entry(version=version)]}),
        encoding="utf-8")
    return path


@pytest.mark.parametrize("bad", [1.5, 1.0, True, False, "2", None, "abc"])
def test_compile_rejects_non_integer_version(bad):
    with pytest.raises(AcceptedToolError):
        _compile(_entry(version=bad))


def test_compile_rejects_infinite_float_version():
    with pytest.raises(AcceptedToolError):
        _compile(_entry(version=float("inf")))


@pytest.mark.parametrize("bad", [1.5, True, "2", None, "abc"])
def test_load_tools_rejects_non_integer_version(tmp_path, bad):
    path = _write(tmp_path, bad)
    with pytest.raises(AcceptedToolError):
        load_tools(path)


def test_control_valid_integer_versions_and_default_preserved():
    assert _compile(_entry(version=1))["version"] == 1
    assert _compile(_entry(version=9))["version"] == 9
    assert _compile(_entry(version=0))["version"] == 0
    item = _entry()
    item.pop("version")
    assert _compile(item)["version"] == 1


def test_control_bundled_tools_load_and_route():
    tools = load_tools()
    assert tools["add_minutes"]["version"] == 9
    routed = route_accepted_tool(
        "What time is 23:50 plus 20 minutes? End with 'Answer: HH:MM'.")
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 00:10"


def test_control_existing_validation_unchanged(tmp_path):
    bad_hash = _entry(code_sha256="0" * 64)
    with pytest.raises(AcceptedToolError, match="code hash mismatch"):
        _compile(bad_hash)
    path = tmp_path / "bad_tools.json"
    path.write_text(json.dumps({"tools": "not-a-list"}), encoding="utf-8")
    with pytest.raises(AcceptedToolError):
        load_tools(path)
