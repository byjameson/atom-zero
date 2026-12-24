"""Hidden audit85 tests: plan_audit.load_session_plan_runs deep JSON recursion.

Target region: atomzero/plan_audit.py::load_session_plan_runs (lines 155:157).
`json.loads` on deeply nested valid JSON raises RecursionError, which escapes
load_session_plan_runs and main()'s (OSError, ValueError) handler. Base tests
below fail with RecursionError; fixed converts it to ValueError and CLI exit 2.
"""
from __future__ import annotations

import json

import pytest

from atomzero.plan_audit import load_session_plan_runs
from atomzero.plan_audit import main as plan_audit_main


def _write(tmp_path, text):
    path = tmp_path / "session.json"
    path.write_text(text, encoding="utf-8")
    return path


def _deep_array(depth=2500):
    return "[" * depth + "]" * depth


def _deep_object(depth=2500):
    return '{"plan_runs":' + "[" * depth + "]" * depth + "}"


def _valid_runs():
    return [
        {
            "at": "2026-01-01T00:00:00Z",
            "status": "ok",
            "confirm": False,
            "tools": [{"name": "read"}],
            "error": None,
        },
        {
            "at": "2026-01-02T00:00:00Z",
            "status": "error",
            "confirm": True,
            "tools": [],
            "error": "boom",
        },
        {
            "at": "2026-01-03T00:00:00Z",
            "status": "ok",
            "confirm": True,
            "tools": ["read"],
            "error": "",
        },
    ]


def test_deep_nested_array_raises_value_error(tmp_path):
    path = _write(tmp_path, _deep_array())
    with pytest.raises(ValueError):
        load_session_plan_runs(path)


def test_deep_nested_object_raises_value_error(tmp_path):
    path = _write(tmp_path, _deep_object())
    with pytest.raises(ValueError):
        load_session_plan_runs(path)


def test_deeper_nested_payload_raises_value_error(tmp_path):
    path = _write(tmp_path, _deep_array(4000))
    with pytest.raises(ValueError):
        load_session_plan_runs(path)


def test_cli_returns_two_for_deep_json(tmp_path, capsys):
    path = _write(tmp_path, _deep_array())
    rc = plan_audit_main(["--session", str(path), "--json"])
    captured = capsys.readouterr()
    assert rc == 2
    assert "atomzero-plan:" in captured.err
    assert "Traceback" not in captured.err


def test_cli_returns_two_for_deep_object(tmp_path, capsys):
    path = _write(tmp_path, _deep_object())
    rc = plan_audit_main(["--session", str(path), "--json"])
    captured = capsys.readouterr()
    assert rc == 2
    assert "atomzero-plan:" in captured.err


def test_json_list_raises_object_value_error(tmp_path):
    path = _write(tmp_path, json.dumps([1, 2, 3]))
    with pytest.raises(ValueError, match="session memory must be a JSON object"):
        load_session_plan_runs(path)


def test_malformed_json_raises_value_error(tmp_path):
    path = _write(tmp_path, "{not json")
    with pytest.raises(ValueError):
        load_session_plan_runs(path)


def test_missing_file_raises_oserror(tmp_path):
    with pytest.raises(OSError):
        load_session_plan_runs(tmp_path / "missing.json")


def test_valid_session_returns_bounded_recent_runs(tmp_path):
    path = _write(tmp_path, json.dumps({"plan_runs": _valid_runs()}))
    runs = load_session_plan_runs(path, limit=2)
    assert len(runs) == 2
    assert runs[-1]["at"] == "2026-01-03T00:00:00Z"


def test_valid_session_missing_plan_runs_returns_empty(tmp_path):
    path = _write(tmp_path, json.dumps({"memory": {}}))
    assert load_session_plan_runs(path) == []


def test_non_list_plan_runs_raises_value_error(tmp_path):
    path = _write(tmp_path, json.dumps({"plan_runs": "bad"}))
    with pytest.raises(ValueError, match="plan_runs"):
        load_session_plan_runs(path)


def test_cli_valid_session_returns_zero(tmp_path, capsys):
    path = _write(tmp_path, json.dumps({"plan_runs": _valid_runs()}))
    rc = plan_audit_main(["--session", str(path), "--json"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "Traceback" not in captured.err
    data = json.loads(captured.out)
    assert isinstance(data, list)
    assert len(data) == 3
