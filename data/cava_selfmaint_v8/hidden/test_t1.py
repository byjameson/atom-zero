import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.scoreboard import (
    _validate,
    record_run,
    summarize_runs,
    verify_runs,
)


def _valid_runs():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=1,
               now="2026-01-01T00:00:00Z")
    record_run(runs, commit="bbbbbbb", tests_passed=2,
               now="2026-01-02T00:00:00Z")
    return runs


def test_verify_counts_only_valid_entries():
    runs = _valid_runs()
    runs.insert(1, {"bad": 1})
    report = verify_runs(runs)
    assert report["ok"] is False
    assert report["entries"] == 2
    assert report["errors"]


def test_validate_keeps_later_valid_entries():
    runs = _valid_runs()
    runs.insert(0, {"bad": 1})
    errors, valid = _validate(runs)
    assert errors
    assert len(valid) == 2
    assert [entry["commit"] for entry in valid] == ["aaaaaaa", "bbbbbbb"]


def test_all_valid_and_summarize_guard():
    assert verify_runs(_valid_runs()) == {
        "ok": True, "entries": 2, "errors": []}
    with pytest.raises(ValueError):
        summarize_runs([{"bad": 1}])
