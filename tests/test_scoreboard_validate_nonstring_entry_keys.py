"""Hidden audit61 tests 3/4: scoreboard._validate non-string entry keys.

Target: atomzero/scoreboard.py::_validate() (reached via verify_runs,
summarize_runs and write_jsonl). Unknown keys are computed with
`sorted(set(entry) - RECORD_KEYS)` and joined with ", ".join(unknown) without
converting keys to strings. A direct entry dict containing non-string keys
raises TypeError from sorted/join instead of being reported as an unknown-key
validation error, so verify_runs leaks TypeError and summarize_runs/write_jsonl
leak it instead of their contextual ValueError. Non-string unknown keys must
be reported as validation errors; valid entries and existing validation stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.scoreboard import (
    summarize_runs,
    verify_runs,
    write_jsonl,
)


def _record(**overrides):
    record = {
        "version": 1,
        "at": "2026-01-01T00:00:00Z",
        "commit": "abcdef0",
        "tests_passed": 3,
        "tests_failed": 0,
        "benchmark_passed": 0,
        "benchmark_total": 0,
        "aisc_passed": 0,
        "aisc_total": 0,
        "note_id": "",
    }
    record.update(overrides)
    return record


def _unknown_error(result):
    return [error for error in result["errors"] if "unknown key" in error]


# ---------------------------------------------------------------- defects

def test_defect_verify_runs_int_key_reports_error_not_typeerror():
    result = verify_runs([{1: "x"}])
    assert result["ok"] is False
    assert result["entries"] == 0
    errors = _unknown_error(result)
    assert errors and "1" in errors[0]


def test_defect_verify_runs_none_key_reports_error():
    result = verify_runs([{None: "x"}])
    assert result["ok"] is False
    errors = _unknown_error(result)
    assert errors and "None" in errors[0]


def test_defect_verify_runs_mixed_str_and_int_keys_reports_error():
    entry = _record()
    entry[2] = "x"
    result = verify_runs([entry])
    assert result["ok"] is False
    errors = _unknown_error(result)
    assert errors and "2" in errors[0]


def test_defect_verify_runs_float_and_tuple_keys_reported():
    result = verify_runs([{3.5: "x", (1, 2): "y"}])
    assert result["ok"] is False
    errors = _unknown_error(result)
    assert errors and "3.5" in errors[0] and "(1, 2)" in errors[0]


def test_defect_nonstring_key_and_content_key_both_reported():
    result = verify_runs([{1: "x", "text": "secret"}])
    assert result["ok"] is False
    assert any("content key" in error for error in result["errors"])
    assert _unknown_error(result)


def test_defect_summarize_runs_nonstring_key_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="invalid scoreboard|unknown key"):
        summarize_runs([{1: "x"}])
    entry = _record()
    entry[None] = "x"
    with pytest.raises(ValueError, match="invalid scoreboard|unknown key"):
        summarize_runs([entry])


def test_defect_write_jsonl_nonstring_key_raises_value_error_no_file(tmp_path):
    target = tmp_path / "board.jsonl"
    with pytest.raises(ValueError, match="invalid scoreboard|unknown key"):
        write_jsonl(target, [{1: "x"}])
    assert not target.exists()


def test_defect_nonstring_key_does_not_hide_other_errors():
    result = verify_runs([{1: "x", "version": "bad"}])
    assert result["ok"] is False
    assert _unknown_error(result)
    assert any("version" in error for error in result["errors"])


# ---------------------------------------------------------------- controls

def test_control_valid_record_verifies_and_summarizes():
    record = _record()
    result = verify_runs([record])
    assert result == {"ok": True, "entries": 1, "errors": []}
    summary = summarize_runs([record])
    assert summary["runs"] == 1
    assert summary["latest"]["commit"] == "abcdef0"
    assert summary["green"] is True


def test_control_unknown_string_keys_still_reported_sorted():
    entry = _record(zzz=1, aaa=2)
    result = verify_runs([entry])
    assert result["ok"] is False
    errors = _unknown_error(result)
    assert errors == ["entry 0: unknown key(s): aaa, zzz"]


def test_control_forbidden_content_key_still_reported():
    result = verify_runs([_record(text="secret")])
    assert result["ok"] is False
    assert any("content key(s) not allowed: text" in error
               for error in result["errors"])


def test_control_non_mapping_and_non_list_entries_unchanged():
    assert verify_runs("bad")["errors"] == ["runs must be a list"]
    result = verify_runs([["bad"]])
    assert result["errors"] == ["entry 0: must be a mapping"]


def test_control_valid_write_jsonl_roundtrip(tmp_path):
    target = tmp_path / "board.jsonl"
    entry = _record()
    write_jsonl(target, [entry])
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["commit"] == "abcdef0"
