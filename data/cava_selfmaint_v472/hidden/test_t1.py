"""Hidden audit78 tests: agent_bridge._load_plan deep JSON recursion.

Target: atomzero/agent_bridge.py::_load_plan(). json.loads is unguarded, so
deeply nested plan JSON raises RecursionError out of _load_plan and main()
(which catches OSError/ValueError/JSONDecodeError), instead of ValueError and
CLI exit 2. Deep JSON must raise ValueError; valid/BOM/moderate-depth JSON,
non-object JSON, malformed JSON and missing files stay unchanged. CPU-only.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.agent_bridge import _load_plan, main

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


# ---------------------------------------------------------------- defects

def test_defect_deep_array_stdin_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
    with pytest.raises(ValueError):
        _load_plan("-")


def test_defect_deep_object_file_raises_value_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(ValueError):
        _load_plan(str(path))


def test_defect_deep_object_stdin_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_OBJECT))
    with pytest.raises(ValueError):
        _load_plan("-")


def test_defect_cli_deep_file_returns_two(tmp_path, capsys):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    code = main(["--plan", str(path), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("input error:")


def test_defect_deep_plan_never_leaks_recursion_error(tmp_path, monkeypatch):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    for target, value in (("file", str(path)), ("stdin", "-")):
        if value == "-":
            monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
        try:
            _load_plan(value)
        except ValueError:
            pass
        except RecursionError:
            pytest.fail(f"RecursionError leaked for {target}")
        else:
            pytest.fail(f"expected ValueError for {target}")


# ---------------------------------------------------------------- controls

def test_control_valid_plan_file_unchanged(tmp_path):
    payload = {"actions": [{"action_id": "a1"}]}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _load_plan(str(path)) == payload


def test_control_bom_file_accepted_unchanged(tmp_path):
    payload = {"actions": [{"action_id": "a1"}]}
    path = tmp_path / "bom.json"
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    assert _load_plan(str(path)) == payload


def test_control_stdin_valid_json_unchanged(monkeypatch):
    payload = {"actions": [{"action_id": "a1"}], "role": "Implementer"}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert _load_plan("-") == payload


def test_control_non_object_json_rejected_unchanged(tmp_path):
    for text in ("[1, 2, 3]", '"text"', "42", "null"):
        path = tmp_path / "nonobj.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="plan must be a JSON object"):
            _load_plan(str(path))


def test_control_malformed_and_missing_file_unchanged(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        _load_plan(str(bad))
    with pytest.raises(FileNotFoundError):
        _load_plan(str(tmp_path / "missing.json"))


def test_control_moderate_nesting_loads_unchanged(tmp_path):
    nested = {"leaf": 1}
    for _ in range(100):
        nested = {"a": nested}
    path = tmp_path / "moderate.json"
    path.write_text(json.dumps(nested), encoding="utf-8")
    assert _load_plan(str(path)) == nested
