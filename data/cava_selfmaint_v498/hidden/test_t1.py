"""Hidden audit84 tests: improvement._payload_from_args deep JSON stdin.

Target: atomzero/improvement.py::_payload_from_args. The bare-stdin payload
branch calls json.loads(raw) unguarded, so deeply nested JSON leaks
RecursionError out of main() (which catches OSError/ValueError) instead of a
ValueError/exit code 2. Deep stdin JSON must raise ValueError; valid, empty,
non-dict, malformed and CLI-path controls stay unchanged.
"""
from __future__ import annotations

import io
import json
import sys
import types

import pytest

from atomzero import improvement


_DESTS = ("claims_json", "gaps_json", "feedback_json", "freshness_json",
          "reliability_json", "aisc_coverage_json", "scoreboard_json",
          "drift_json", "runner_audit_json", "self_code_json",
          "adapter_json", "history_json")


def _empty_args(**overrides):
    values = {name: "" for name in _DESTS}
    values.update(overrides)
    return types.SimpleNamespace(**values)


DEEP_ARRAY = "[" * 3000 + "]" * 3000
DEEP_OBJECT = '{"a":' * 3000 + "1" + "}" * 3000


# ---------------------------------------------------------------- defects

def test_defect_deep_array_stdin_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(_empty_args())
    assert not isinstance(excinfo.value, RecursionError)
    assert "deep" in str(excinfo.value).lower() or "nested" in str(excinfo.value).lower()


def test_defect_deep_object_stdin_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_OBJECT))
    with pytest.raises(ValueError):
        improvement._payload_from_args(_empty_args())


def test_defect_deep_array_depth_3000_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("[" * 3000 + "]" * 3000))
    with pytest.raises(ValueError):
        improvement._payload_from_args(_empty_args())


def test_defect_main_deep_stdin_returns_2_no_traceback(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
    code = improvement.main([])
    captured = capsys.readouterr()
    assert code == 2
    assert "error:" in captured.err
    assert "Traceback" not in captured.err


# ---------------------------------------------------------------- controls

def test_shallow_valid_stdin_payload_unchanged(monkeypatch):
    payload = {"claims": {"ok": True}}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    result = improvement._payload_from_args(_empty_args())
    assert result == {"claim_audit": {"ok": True}}


def test_empty_stdin_error_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(_empty_args())
    assert "no input payload" in str(excinfo.value)


def test_whitespace_stdin_error_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("   \n\t  "))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(_empty_args())
    assert "no input payload" in str(excinfo.value)


def test_non_dict_stdin_error_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("[1, 2, 3]"))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(_empty_args())
    assert "stdin payload must be a JSON object" in str(excinfo.value)


def test_empty_object_stdin_error_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(_empty_args())
    assert "empty input payload" in str(excinfo.value)


def test_invalid_json_syntax_still_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("{not json"))
    with pytest.raises(ValueError):
        improvement._payload_from_args(_empty_args())


def test_unknown_stdin_key_error_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"mystery": 1}'))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(_empty_args())
    assert "unknown input key" in str(excinfo.value)


def test_deep_file_payload_path_still_value_error(monkeypatch, tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    with pytest.raises(ValueError) as excinfo:
        improvement._payload_from_args(
            _empty_args(gaps_json=str(path)))
    assert not isinstance(excinfo.value, RecursionError)
    assert "deep" in str(excinfo.value).lower() or "nested" in str(excinfo.value).lower()
