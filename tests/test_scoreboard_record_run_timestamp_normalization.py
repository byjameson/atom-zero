"""Hidden tests for scoreboard.record_run timestamp normalization.

Defect: _stamp accepts valid ISO strings with surrounding whitespace or a
lowercase ``z`` suffix and returns the original string unchanged. record_run
stored that raw value in ``at``, so records created by record_run could fail
verify_runs/summarize_runs/write_jsonl with "at must be an ISO-8601
timestamp".
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from atomzero.scoreboard import (
    record_run,
    summarize_runs,
    verify_runs,
    write_jsonl,
)


def _run(now):
    runs = []
    record = record_run(runs, commit="514632e", tests_passed=3, now=now)
    return runs, record


def test_whitespace_around_z_timestamp_is_normalized_and_valid():
    runs, record = _run(" 2026-01-01T00:00:00Z ")
    assert record["at"] == "2026-01-01T00:00:00Z"
    assert verify_runs(runs)["ok"] is True


def test_lowercase_z_timestamp_is_normalized_and_valid():
    runs, record = _run("2026-01-01T00:00:00z")
    assert record["at"] == "2026-01-01T00:00:00Z"
    assert verify_runs(runs)["ok"] is True


def test_whitespace_and_lowercase_z_timestamp_is_normalized():
    runs, record = _run(" 2026-01-01T00:00:00z ")
    assert record["at"] == "2026-01-01T00:00:00Z"
    assert verify_runs(runs)["ok"] is True


def test_whitespace_around_date_only_timestamp_is_normalized():
    runs, record = _run(" 2026-01-01 ")
    assert record["at"] == "2026-01-01"
    assert verify_runs(runs)["ok"] is True


def test_whitespace_around_offset_timestamp_is_normalized():
    runs, record = _run(" 2026-01-01T00:00:00+02:00 ")
    assert record["at"] == "2026-01-01T00:00:00+02:00"
    assert verify_runs(runs)["ok"] is True


def test_summarize_runs_accepts_record_with_whitespace_timestamp():
    runs, _record = _run(" 2026-01-01T00:00:00Z ")
    summary = summarize_runs(runs)
    assert summary["runs"] == 1
    assert summary["latest"]["commit"] == "514632e"


def test_write_jsonl_accepts_record_with_lowercase_z_timestamp(tmp_path):
    runs, _record = _run("2026-01-01T00:00:00z")
    path = tmp_path / "scoreboard.jsonl"
    write_jsonl(path, runs)
    assert path.is_file()


def test_control_utc_datetime_stamp_is_unchanged():
    runs, record = _run(datetime(2026, 11, 23, 12, 0,
                                 tzinfo=timezone.utc))
    assert record["at"] == "2026-11-23T12:00:00Z"
    assert verify_runs(runs)["ok"] is True


def test_control_naive_datetime_is_treated_as_utc():
    runs, record = _run(datetime(2026, 11, 23, 12, 0))
    assert record["at"] == "2026-11-23T12:00:00Z"
    assert verify_runs(runs)["ok"] is True


def test_control_canonical_iso_strings_are_unchanged():
    for value in ("2026-11-23T12:00:00Z", "2026-11-23T12:00:00+02:00",
                  "2026-11-23"):
        runs, record = _run(value)
        assert record["at"] == value
        assert verify_runs(runs)["ok"] is True


def test_control_note_is_hashed_and_not_stored():
    runs = []
    record = record_run(
        runs, commit="514632e", tests_passed=3,
        note="private release note", now="2026-11-23T12:00:00Z")
    assert len(record["note_id"]) == 16
    assert "private release note" not in str(record)
    assert verify_runs(runs)["ok"] is True


def test_control_invalid_now_raises_without_appending():
    for bad in ("yesterday", "2026-02-30T00:00:00Z", "", 123, True):
        runs = []
        with pytest.raises(ValueError):
            record_run(runs, commit="514632e", tests_passed=1, now=bad)
        assert runs == []


def test_control_invalid_commit_and_counts_still_rejected():
    with pytest.raises(ValueError):
        record_run([], commit="XYZ", tests_passed=1)
    with pytest.raises(ValueError):
        record_run([], commit="514632e", tests_passed=-1)
    with pytest.raises(ValueError):
        record_run([], commit="514632e", tests_passed=1,
                   benchmark_passed=2, benchmark_total=1)


def test_control_summary_latest_and_delta_unchanged():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=100, tests_failed=1,
               now="2026-11-20T00:00:00Z")
    record_run(runs, commit="bbbbbbb", tests_passed=120, tests_failed=0,
               now="2026-11-21T00:00:00Z")
    summary = summarize_runs(runs)
    assert summary["latest"]["commit"] == "bbbbbbb"
    assert summary["delta"]["tests_passed"] == 20
    assert summary["green"] is True


def test_control_record_still_accepts_fractional_seconds():
    runs, record = _run("2026-11-23T12:00:00.500+00:00")
    assert record["at"] == "2026-11-23T12:00:00.500+00:00"
    assert verify_runs(runs)["ok"] is True
