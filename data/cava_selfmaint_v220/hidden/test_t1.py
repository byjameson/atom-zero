"""Hidden tests for scoreboard._stamp invalid/falsy timestamp validation."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from atomzero.scoreboard import _stamp, record_run, verify_runs


@pytest.mark.parametrize("bad_now", [
    123, 0, True, "", "yesterday", [], "2026-13-40T00:00:00Z"])
def test_stamp_rejects_non_datetime_non_iso_values(bad_now):
    with pytest.raises(ValueError):
        _stamp(bad_now)


@pytest.mark.parametrize("bad_now", [0, "2026-02-30T00:00:00Z"])
def test_record_run_rejects_bad_now_without_appending(bad_now):
    runs = []
    with pytest.raises(ValueError):
        record_run(runs, commit="514632e", tests_passed=1, now=bad_now)
    assert runs == []


def test_control_valid_datetime_and_iso_strings_unchanged():
    aware = datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)
    naive = datetime(2026, 11, 23, 12, 0)
    assert _stamp(aware) == "2026-11-23T12:00:00Z"
    assert _stamp(naive) == "2026-11-23T12:00:00Z"
    assert _stamp("2026-11-23T12:00:00Z") == "2026-11-23T12:00:00Z"
    assert _stamp("2026-11-23T12:00:00+02:00") == (
        "2026-11-23T12:00:00+02:00")
    assert _stamp("2026-11-23") == "2026-11-23"


def test_control_none_and_valid_record_run_still_work():
    stamp = _stamp(None)
    assert len(stamp) == 20 and stamp.endswith("Z")
    runs = []
    record = record_run(
        runs, commit="514632e", tests_passed=3,
        now="2026-11-23T12:00:00Z")
    assert record["at"] == "2026-11-23T12:00:00Z"
    assert verify_runs(runs)["ok"] is True


def test_control_invalid_commit_and_counts_still_rejected():
    with pytest.raises(ValueError):
        record_run([], commit="XYZ", tests_passed=1)
    with pytest.raises(ValueError):
        record_run([], commit="514632e", tests_passed=-1)
    with pytest.raises(ValueError):
        record_run([], commit="514632e", tests_passed=1,
                   benchmark_passed=2, benchmark_total=1)
