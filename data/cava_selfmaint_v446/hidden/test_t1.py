"""Hidden audit71 tests: reliability.load_jsonl deep JSON recursion.

Target: atomzero/reliability.py::load_jsonl(). json.loads is wrapped in
except (json.JSONDecodeError, ValueError); deeply nested JSON raises
RecursionError, escaping load_jsonl and CLI main() instead of ValueError
("... invalid JSON ...") / exit code 2. Deep JSON lines must raise ValueError;
ordinary malformed JSON, duplicate-key rejection, BOM/valid lines, missing
files and non-object entries stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.reliability import load_jsonl, main


def _deep_array(depth: int = 1500) -> str:
    return "[" * depth + "]" * depth


def _deep_object(depth: int = 1500) -> str:
    return '{"x":' * depth + "1" + "}" * depth


# ---------------------------------------------------------------- defects

def test_defect_deep_array_line_raises_value_error(tmp_path):
    path = tmp_path / "deep_array.jsonl"
    path.write_text(_deep_array() + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_jsonl(path)


def test_defect_deep_object_line_raises_value_error(tmp_path):
    path = tmp_path / "deep_object.jsonl"
    path.write_text(_deep_object() + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_jsonl(path)


def test_defect_bom_deep_array_raises_value_error(tmp_path):
    path = tmp_path / "bom_deep.jsonl"
    path.write_bytes(b"\xef\xbb\xbf" + _deep_array().encode("utf-8") + b"\n")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_jsonl(path)


def test_defect_second_line_deep_reports_line_number(tmp_path):
    path = tmp_path / "second.jsonl"
    path.write_text('{"a": 1}\n' + _deep_object() + "\n", encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        load_jsonl(path)
    assert ":2:" in str(excinfo.value)
    assert "invalid JSON" in str(excinfo.value)


def test_defect_cli_verify_deep_returns_two(tmp_path, capsys):
    path = tmp_path / "deep.jsonl"
    path.write_text(_deep_array() + "\n", encoding="utf-8")
    code = main(["--file", str(path), "--verify"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "invalid JSON" in captured.err


def test_defect_cli_summary_deep_returns_two(tmp_path, capsys):
    path = tmp_path / "deep.jsonl"
    path.write_text(_deep_object() + "\n", encoding="utf-8")
    code = main(["--file", str(path), "--summary"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "invalid JSON" in captured.err


def test_defect_cli_verify_json_deep_returns_two(tmp_path, capsys):
    path = tmp_path / "deep.jsonl"
    path.write_text(_deep_array() + "\n", encoding="utf-8")
    code = main(["--file", str(path), "--verify", "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "invalid JSON" in captured.err


# ---------------------------------------------------------------- controls

def test_control_ordinary_malformed_line_still_rejected(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text("{not json\n", encoding="utf-8")
    with pytest.raises(ValueError, match=":1: invalid JSON"):
        load_jsonl(path)


def test_control_duplicate_key_rejection_unchanged(tmp_path):
    path = tmp_path / "dup.jsonl"
    path.write_text('{"a": 1, "a": 2}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate key"):
        load_jsonl(path)


def test_control_valid_bom_blank_and_unicode_lines_load(tmp_path):
    path = tmp_path / "good.jsonl"
    path.write_bytes(
        b"\xef\xbb\xbf" + '{"a": "x\\u2028y"}\n\n   \n{"b": 2}\n'.encode("utf-8"))
    assert load_jsonl(path) == [{"a": "x\u2028y"}, {"b": 2}]


def test_control_missing_file_returns_empty(tmp_path):
    assert load_jsonl(tmp_path / "missing.jsonl") == []


def test_control_non_object_entry_still_rejected(tmp_path):
    path = tmp_path / "list.jsonl"
    path.write_text("[1, 2]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        load_jsonl(path)
