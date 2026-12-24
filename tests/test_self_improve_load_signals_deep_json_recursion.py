"""Hidden audit83 tests: self_improve._load_signals deep JSON recursion.

Target: atomzero/self_improve.py::_load_signals. json.loads can raise
RecursionError on deeply nested JSON; _load_signals guards nothing, so callers
receive raw RecursionError instead of RunnerError. Deeply nested JSON from a
file or stdin must raise RunnerError; normal JSON/dict/non-dict/error controls
stay unchanged.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.self_improve import RunnerError, _load_signals


DEEP_OBJECT = '{"a":' * 2000 + '1' + '}' * 2000
DEEP_ARRAY = '[' * 2000 + ']' * 2000


# ---------------------------------------------------------------- defects

def test_defect_deep_object_file_raises_runner_error(tmp_path):
    path = tmp_path / "deep_obj.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(RunnerError):
        _load_signals(str(path))


def test_defect_deep_array_file_raises_runner_error(tmp_path):
    path = tmp_path / "deep_arr.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    with pytest.raises(RunnerError):
        _load_signals(str(path))


def test_defect_deep_stdin_raises_runner_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_OBJECT))
    with pytest.raises(RunnerError):
        _load_signals("-")


def test_defect_deep_depth_3000_raises_runner_error(tmp_path):
    path = tmp_path / "deep3000.json"
    path.write_text("[" * 3000 + "]" * 3000, encoding="utf-8")
    with pytest.raises(RunnerError):
        _load_signals(str(path))


def test_defect_deep_utf8_bom_file_raises_runner_error(tmp_path):
    path = tmp_path / "deep_bom.json"
    path.write_bytes(b"\xef\xbb\xbf" + DEEP_OBJECT.encode("utf-8"))
    with pytest.raises(RunnerError):
        _load_signals(str(path))


def test_defect_deep_error_not_recursion_and_mentions_signals(tmp_path):
    path = tmp_path / "deep_msg.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(RunnerError) as excinfo:
        _load_signals(str(path))
    assert not isinstance(excinfo.value, RecursionError)
    assert "signals" in str(excinfo.value).lower()


# ---------------------------------------------------------------- controls

def test_valid_dict_file_unchanged(tmp_path):
    path = tmp_path / "signals.json"
    path.write_text(json.dumps({"alpha": 1, "nested": {"ok": True}}),
                    encoding="utf-8")
    assert _load_signals(str(path)) == {"alpha": 1, "nested": {"ok": True}}


def test_valid_dict_stdin_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"x": [1, 2]}'))
    assert _load_signals("-") == {"x": [1, 2]}


def test_non_dict_file_still_runner_error(tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(RunnerError) as excinfo:
        _load_signals(str(path))
    assert "signals must be a JSON object" in str(excinfo.value)


def test_non_dict_stdin_still_runner_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("123"))
    with pytest.raises(RunnerError):
        _load_signals("-")


def test_malformed_json_still_json_decode_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        _load_signals(str(path))


def test_moderately_nested_valid_object_loads(tmp_path):
    payload = {"a": {"b": {"c": [1, 2, {"d": "e"}]}}}
    path = tmp_path / "moderate.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _load_signals(str(path)) == payload
