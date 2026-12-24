"""Hidden audit78 tests: adapter_candidates._load_json deep JSON recursion.

Target: atomzero/adapter_candidates.py::_load_json(). json.loads is unguarded,
so deeply nested candidate/gate/comparison JSON raises RecursionError out of
_load_json and the CLI error handler instead of ValueError / exit 2. Deep JSON
must raise ValueError; valid/BOM/moderate-depth JSON, non-object JSON,
malformed JSON and missing files stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.adapter_candidates import _load_json

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


# ---------------------------------------------------------------- defects

def test_defect_deep_array_stdin_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
    with pytest.raises(ValueError):
        _load_json("-")


def test_defect_deep_object_file_raises_value_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(ValueError):
        _load_json(str(path))


def test_defect_deep_array_file_raises_value_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    with pytest.raises(ValueError):
        _load_json(str(path))


def test_defect_deep_json_never_leaks_recursion_error(tmp_path, monkeypatch):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    for value in (str(path), "-"):
        if value == "-":
            monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_OBJECT))
        try:
            _load_json(value)
        except ValueError:
            pass
        except RecursionError:
            pytest.fail(f"RecursionError leaked for {value}")
        else:
            pytest.fail(f"expected ValueError for {value}")


# ---------------------------------------------------------------- controls

def test_control_valid_json_file_unchanged(tmp_path):
    payload = {"examples": 1, "baseline": {"loss": 1.2}}
    path = tmp_path / "valid.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _load_json(str(path)) == payload


def test_control_bom_file_accepted_unchanged(tmp_path):
    payload = {"examples": 1}
    path = tmp_path / "bom.json"
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    assert _load_json(str(path)) == payload


def test_control_stdin_valid_json_unchanged(monkeypatch):
    payload = {"examples": 2, "adapter": {"loss": 1.0}}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert _load_json("-") == payload


def test_control_non_object_json_rejected_unchanged(tmp_path):
    for text in ("[1, 2, 3]", '"text"', "42", "null"):
        path = tmp_path / "nonobj.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="must contain a JSON object"):
            _load_json(str(path))


def test_control_malformed_and_missing_file_unchanged(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        _load_json(str(bad))
    with pytest.raises(FileNotFoundError):
        _load_json(str(tmp_path / "missing.json"))


def test_control_moderate_nesting_loads_unchanged(tmp_path):
    nested = {"leaf": 1}
    for _ in range(100):
        nested = {"a": nested}
    path = tmp_path / "moderate.json"
    path.write_text(json.dumps(nested), encoding="utf-8")
    assert _load_json(str(path)) == nested
