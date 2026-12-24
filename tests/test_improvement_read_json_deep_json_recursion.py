"""Hidden audit76 tests: improvement._read_json deep JSON recursion.

Target: atomzero/improvement.py::_read_json(). json.loads is unguarded, so
deeply nested JSON raises RecursionError out of _read_json and main() (which
catches only OSError/ValueError), instead of ValueError and CLI exit code 2.
Deep JSON must raise ValueError and CLI return 2; valid/BOM/moderate-depth
JSON, empty/malformed JSON and missing files stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.improvement import _read_json, main

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


# ---------------------------------------------------------------- defects

def test_defect_read_json_deep_array_stdin_raises_value_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_ARRAY))
    with pytest.raises(ValueError, match="nested too deeply"):
        _read_json("-")


def test_defect_read_json_deep_object_file_raises_value_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_OBJECT, encoding="utf-8")
    with pytest.raises(ValueError, match="nested too deeply"):
        _read_json(str(path))


def test_defect_cli_deep_file_returns_two(tmp_path, capsys):
    path = tmp_path / "deep.json"
    path.write_text(DEEP_ARRAY, encoding="utf-8")
    code = main(["--gaps-json", str(path), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error:")
    assert "nested too deeply" in captured.err


def test_defect_cli_deep_stdin_returns_two(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(DEEP_OBJECT))
    code = main(["--gaps-json", "-", "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error:")
    assert "nested too deeply" in captured.err


def test_defect_deep_json_never_leaks_recursion_error(monkeypatch):
    for payload in (DEEP_ARRAY, DEEP_OBJECT):
        monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
        try:
            _read_json("-")
        except ValueError:
            pass
        except RecursionError:
            pytest.fail("RecursionError leaked from _read_json")
        else:
            pytest.fail("expected ValueError")


# ---------------------------------------------------------------- controls

def test_control_valid_json_file_and_stdin_unchanged(tmp_path, monkeypatch):
    payload = {"gaps": [{"id": "g1"}]}
    path = tmp_path / "valid.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert _read_json(str(path)) == payload
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert _read_json("-") == payload


def test_control_bom_file_and_empty_malformed_unchanged(tmp_path, monkeypatch):
    payload = {"claims": {"unsupported": 1}}
    bom = tmp_path / "bom.json"
    bom.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload).encode("utf-8"))
    assert _read_json(str(bom)) == payload
    monkeypatch.setattr(sys, "stdin", io.StringIO("   "))
    with pytest.raises(ValueError, match="empty JSON input"):
        _read_json("-")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        _read_json(str(bad))
    with pytest.raises(FileNotFoundError):
        _read_json(str(tmp_path / "missing.json"))


def test_control_moderate_nesting_loads_unchanged(tmp_path):
    nested = {"leaf": 1}
    for _ in range(100):
        nested = {"a": nested}
    path = tmp_path / "moderate.json"
    path.write_text(json.dumps(nested), encoding="utf-8")
    assert _read_json(str(path)) == nested


def test_control_cli_valid_and_malformed_unchanged(tmp_path, capsys):
    valid = tmp_path / "gaps.json"
    valid.write_text(json.dumps(
        [{"id": "g1", "query": "Q", "status": "pending"}]), encoding="utf-8")
    code = main(["--gaps-json", str(valid), "--json"])
    captured = capsys.readouterr()
    assert code == 0
    assert json.loads(captured.out)["actions"][0]["kind"] == "knowledge_gaps"
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    code = main(["--gaps-json", str(bad), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error:")


def test_control_cli_missing_file_exits_two(tmp_path, capsys):
    code = main(["--gaps-json", str(tmp_path / "missing.json"), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error:")
