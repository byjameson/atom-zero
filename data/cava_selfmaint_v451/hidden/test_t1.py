"""Hidden audit72 tests: self_code_diff._load deep JSON recursion.

Target: atomzero/self_code_diff.py::_load(). It catches only (OSError,
json.JSONDecodeError) around json.loads; deeply nested JSON raises
RecursionError, escaping _load/main (which catches ValueError) instead of
ValueError('could not read ...') / exit 2. Also invalid UTF-8 and JSON int
limit ValueError must be wrapped. Deep/invalid inputs must yield wrapped
ValueError (CLI exit 2); valid compare behavior and error messages stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.self_code_diff import _load, main


def _deep_object(depth: int = 2000) -> str:
    return '{"x":' * depth + "1" + "}" * depth


def _deep_array(depth: int = 2000) -> str:
    return "[" * depth + "]" * depth


def _finding(finding_id, severity="medium", line=10):
    return {
        "finding_id": finding_id,
        "kind": "broad_exception",
        "severity": severity,
        "path": "src/atomzero/mod.py",
        "line": line,
        "message": "message",
        "evidence": "",
    }


def _report(*findings):
    return {"findings": list(findings), "auto_apply": False,
            "weights_changed": False}


# ---------------------------------------------------------------- defects

def test_defect_deep_object_stdin_raises_wrapped_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_object()))
    with pytest.raises(ValueError, match="could not read"):
        _load("-")


def test_defect_cli_deep_stdin_returns_two(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_object()))
    code = main(["-", "-"])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err
    assert captured.out == ""


def test_defect_deep_array_stdin_raises_wrapped_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_array()))
    with pytest.raises(ValueError, match="could not read"):
        _load("-")


def test_defect_deep_after_with_valid_before_cli_returns_two(
        tmp_path, monkeypatch, capsys):
    before = tmp_path / "before.json"
    before.write_text(json.dumps(_report(_finding("sc-1"))),
                      encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", io.StringIO(_deep_object()))
    code = main([str(before), "-"])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err
    assert captured.out == ""


def test_defect_deep_file_raises_wrapped_value_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(_deep_object(), encoding="utf-8")
    with pytest.raises(ValueError, match="could not read"):
        _load(str(path))


def test_defect_oversized_int_and_invalid_utf8_wrapped(tmp_path):
    path = tmp_path / "hugeint.json"
    path.write_text('{"findings": [' + "9" * 5000 + "]}",
                    encoding="utf-8")
    with pytest.raises(ValueError, match="could not read"):
        _load(str(path))
    bad = tmp_path / "badutf8.json"
    bad.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ValueError, match="could not read"):
        _load(str(bad))


# ---------------------------------------------------------------- controls

def test_control_shallow_valid_report_loads_unchanged(tmp_path):
    path = tmp_path / "report.json"
    payload = _report(_finding("sc-1", severity="high"))
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _load(str(path)) == payload


def test_control_malformed_json_still_wrapped(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(ValueError, match="could not read"):
        _load(str(path))


def test_control_shallow_array_root_still_rejected(tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ValueError, match="must contain a JSON object"):
        _load(str(path))


def test_control_valid_stdin_and_cli_compare_exit_codes(
        tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_report())))
    assert _load("-") == _report()
    before = tmp_path / "before.json"
    after = tmp_path / "after.json"
    before.write_text(json.dumps(_report()), encoding="utf-8")
    after.write_text(json.dumps(_report(_finding("sc-1"))), encoding="utf-8")
    assert main([str(before), str(after)]) == 1
    capsys.readouterr()
    after2 = tmp_path / "after2.json"
    after2.write_text(json.dumps(_report()), encoding="utf-8")
    assert main([str(before), str(after2)]) == 0
