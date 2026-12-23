"""Hidden audit68 tests: briefing.load_session deep JSON recursion.

Target: atomzero/briefing.py::load_session(). It catches only OSError and
json.JSONDecodeError while reading the session JSON; a deeply nested JSON
document raises RecursionError, which escapes instead of being wrapped in the
documented ValueError("cannot read session: ...") like other unreadable JSON.
Deep documents must raise ValueError; valid sessions, BOM handling, missing
files, non-dict JSON and ordinary malformed JSON stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.briefing import load_session


def _deep_array(depth: int = 2000) -> str:
    return "[" * depth + "]" * depth


def _deep_object(depth: int = 2000) -> str:
    return '{"a":' * depth + "1" + "}" * depth


# ---------------------------------------------------------------- defects

def test_defect_deep_array_raises_value_error(tmp_path):
    path = tmp_path / "deep_array.json"
    path.write_text(_deep_array(), encoding="utf-8")
    with pytest.raises(ValueError):
        load_session(path)


def test_defect_deep_object_raises_value_error(tmp_path):
    path = tmp_path / "deep_object.json"
    path.write_text(_deep_object(), encoding="utf-8")
    with pytest.raises(ValueError):
        load_session(path)


def test_defect_deep_array_error_mentions_cannot_read_session(tmp_path):
    path = tmp_path / "deep_nested.json"
    path.write_text(_deep_array(3000), encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        load_session(path)
    assert "cannot read session" in str(excinfo.value)


def test_defect_deep_object_in_utf8_sig_raises_value_error(tmp_path):
    path = tmp_path / "deep_bom.json"
    path.write_bytes(b"\xef\xbb\xbf" + _deep_object(2500).encode("utf-8"))
    with pytest.raises(ValueError):
        load_session(path)


# ---------------------------------------------------------------- controls

def test_control_valid_session_dict_unchanged(tmp_path):
    path = tmp_path / "session.json"
    payload = {"tasks": [{"id": "t1"}], "goal": "test"}
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert load_session(path) == payload


def test_control_utf8_sig_dict_still_loads(tmp_path):
    path = tmp_path / "session_bom.json"
    payload = {"title": "café"}
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    assert load_session(path) == payload


def test_control_moderately_nested_dict_still_loads(tmp_path):
    path = tmp_path / "nested.json"
    nested = {"leaf": [1, 2, 3]}
    for _ in range(40):
        nested = {"child": nested}
    payload = {"nested": nested}
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert load_session(path) == payload


def test_control_missing_and_empty_paths_return_empty_dict(tmp_path):
    assert load_session(tmp_path / "missing.json") == {}
    assert load_session(None) == {}
    assert load_session("") == {}


def test_control_non_dict_json_returns_empty_dict(tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    assert load_session(path) == {}


def test_control_malformed_json_raises_value_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        load_session(path)
    assert "cannot read session" in str(excinfo.value)
