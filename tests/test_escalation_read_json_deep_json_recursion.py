"""Hidden audit70 tests: escalation._read_json deep JSON recursion.

Target: atomzero/escalation.py::_read_json(). It catches only
json.JSONDecodeError; a valid but deeply nested JSON document raises
RecursionError, which escapes _read_json and main() (main only catches OSError
and ValueError), crashing the CLI instead of returning exit code 2 on invalid
JSON. Deep JSON must raise ValueError("invalid JSON ..."); valid/ordinary
malformed JSON, BOM and stdin rules stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.escalation import _read_json, main

QUERY = "what is the launch code?"


def _deep_array(depth: int = 1500) -> str:
    return "[" * depth + "]" * depth


def _deep_object(depth: int = 1500) -> str:
    return '{"x":' * depth + "1" + "}" * depth


TASK = {"kind": "answer", "confidence": 0.84, "privacy": "public"}


# ---------------------------------------------------------------- defects

def test_defect_read_json_stdin_deep_array_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_array()))
    with pytest.raises(ValueError, match="invalid JSON"):
        _read_json("-", {"used": False})


def test_defect_read_json_stdin_deep_object_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_object()))
    with pytest.raises(ValueError, match="invalid JSON"):
        _read_json("-", {"used": False})


def test_defect_read_json_file_deep_array_raises_value_error(tmp_path):
    path = tmp_path / "deep_array.json"
    path.write_text(_deep_array(), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _read_json(str(path), {"used": False})


def test_defect_read_json_file_deep_object_raises_value_error(tmp_path):
    path = tmp_path / "deep_object.json"
    path.write_text(_deep_object(), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _read_json(str(path), {"used": False})


def test_defect_main_task_json_deep_file_returns_two(tmp_path, capsys):
    path = tmp_path / "deep_task.json"
    path.write_text(_deep_array(), encoding="utf-8")
    code = main(["--task-json", str(path), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "invalid JSON" in captured.err


def test_defect_main_summary_json_deep_file_returns_two(tmp_path, capsys):
    path = tmp_path / "deep_summary.json"
    path.write_text(_deep_object(), encoding="utf-8")
    code = main(["--summary-json", str(path)])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "invalid JSON" in captured.err


def test_defect_main_stdin_deep_returns_two(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_array()))
    code = main(["--task-json", "-", "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "invalid JSON" in captured.err


# ---------------------------------------------------------------- controls

def test_control_valid_json_file_parses(tmp_path):
    path = tmp_path / "valid.json"
    path.write_text(json.dumps({"a": [1, 2], "b": None}), encoding="utf-8")
    assert _read_json(str(path), {"used": False}) == {"a": [1, 2], "b": None}


def test_control_ordinary_malformed_json_raises_value_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _read_json(str(path), {"used": False})


def test_control_empty_and_whitespace_input_raise_value_error(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("   \n\t", encoding="utf-8")
    with pytest.raises(ValueError, match="empty JSON input"):
        _read_json(str(path), {"used": False})


def test_control_bom_prefixed_json_file_parses(tmp_path):
    path = tmp_path / "bom.json"
    path.write_bytes(b"\xef\xbb\xbf" + b'{"ok": true}')
    assert _read_json(str(path), {"used": False}) == {"ok": True}


def test_control_stdin_can_only_be_read_once(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"a": 1}'))
    state = {"used": False}
    assert _read_json("-", state) == {"a": 1}
    with pytest.raises(ValueError, match="stdin can only be read once"):
        _read_json("-", state)


def test_control_cli_valid_file_returns_decision(tmp_path, capsys):
    path = tmp_path / "task.json"
    path.write_text(json.dumps(TASK), encoding="utf-8")
    code = main(["--task-json", str(path), "--json"])
    captured = capsys.readouterr()
    assert code == 0
    assert captured.err == ""
    assert json.loads(captured.out)["route"] == "local"


def test_control_cli_valid_stdin_returns_decision(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(TASK)))
    code = main(["--task-json", "-", "--json"])
    captured = capsys.readouterr()
    assert code == 0
    assert json.loads(captured.out)["route"] == "local"
