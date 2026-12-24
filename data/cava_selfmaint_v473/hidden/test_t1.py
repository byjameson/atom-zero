"""Hidden audit78 tests: agent_runner._load_packet deep JSON recursion.

Target: atomzero/agent_runner.py::_load_packet(). json.loads is unguarded, so
deeply nested packet JSON raises RecursionError out of _load_packet (and the
CLI error handler) instead of the module's RunnerError contract. Deep JSON
must raise RunnerError; valid/BOM/moderate-depth JSON, non-object JSON,
malformed JSON and missing files stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.agent_runner import RunnerError, _load_packet

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


# ---------------------------------------------------------------- defects

def test_defect_deep_array_stdin_raises_runner_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
    with pytest.raises(RunnerError):
        _load_packet("-")


def test_defect_deep_object_file_raises_runner_error(tmp_path):
    path = tmp_path / "packet.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(RunnerError):
        _load_packet(str(path))


def test_defect_deep_array_file_raises_runner_error(tmp_path):
    path = tmp_path / "packet.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    with pytest.raises(RunnerError):
        _load_packet(str(path))


def test_defect_deep_object_stdin_raises_runner_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_OBJECT))
    with pytest.raises(RunnerError):
        _load_packet("-")


def test_defect_deep_packet_never_leaks_recursion_error(tmp_path, monkeypatch):
    path = tmp_path / "packet.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    for value in (str(path), "-"):
        if value == "-":
            monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
        try:
            _load_packet(value)
        except RunnerError:
            pass
        except RecursionError:
            pytest.fail(f"RecursionError leaked for {value}")
        else:
            pytest.fail(f"expected RunnerError for {value}")


# ---------------------------------------------------------------- controls

def test_control_valid_packet_file_unchanged(tmp_path):
    payload = {"action": {"action_id": "a1"}, "allowed_files": ["x.py"]}
    path = tmp_path / "packet.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _load_packet(str(path)) == payload


def test_control_bom_packet_file_accepted_unchanged(tmp_path):
    payload = {"action": {"action_id": "a1"}}
    path = tmp_path / "bom.json"
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    assert _load_packet(str(path)) == payload


def test_control_stdin_valid_packet_unchanged(monkeypatch):
    payload = {"action": {"action_id": "a1"}, "checks": ["pytest:tests"]}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert _load_packet("-") == payload


def test_control_non_object_json_raises_runner_error_unchanged(tmp_path):
    for text in ("[1, 2, 3]", '"text"', "42", "null"):
        path = tmp_path / "nonobj.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(RunnerError, match="packet must be a JSON object"):
            _load_packet(str(path))


def test_control_malformed_and_missing_file_unchanged(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        _load_packet(str(bad))
    with pytest.raises(FileNotFoundError):
        _load_packet(str(tmp_path / "missing.json"))


def test_control_moderate_nesting_loads_unchanged(tmp_path):
    nested = {"leaf": 1}
    for _ in range(100):
        nested = {"a": nested}
    path = tmp_path / "moderate.json"
    path.write_text(json.dumps(nested), encoding="utf-8")
    assert _load_packet(str(path)) == nested
