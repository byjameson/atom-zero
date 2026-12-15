import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.scoreboard import record_run, summarize_runs


def test_offset_timestamps_sort_chronologically():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=100,
               now="2026-11-23T12:00:00+02:00")
    record_run(runs, commit="bbbbbbb", tests_passed=120,
               now="2026-11-23T11:00:00Z")
    summary = summarize_runs(runs)
    assert summary["latest"]["commit"] == "bbbbbbb"
    assert summary["previous"]["commit"] == "aaaaaaa"
    assert summary["delta"]["tests_passed"] == 20


def test_fractional_and_negative_offset_sorting():
    runs = []
    record_run(runs, commit="ccccccc", tests_passed=130,
               now="2026-11-23T10:30:00.500000Z")
    record_run(runs, commit="ddddddd", tests_passed=140,
               now="2026-11-23T09:00:00-02:00")
    summary = summarize_runs(runs)
    assert summary["latest"]["commit"] == "ddddddd"
    assert summary["previous"]["commit"] == "ccccccc"
    assert summary["delta"]["tests_passed"] == 10


def test_same_instant_tie_breaks_by_commit():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=50,
               now="2026-11-23T12:00:00+01:00")
    record_run(runs, commit="bbbbbbb", tests_passed=60,
               now="2026-11-23T11:00:00Z")
    summary = summarize_runs(runs)
    assert summary["latest"]["commit"] == "bbbbbbb"
    assert summary["previous"]["commit"] == "aaaaaaa"
    assert summary["delta"]["tests_passed"] == 10


def test_utc_behavior_and_metadata_preserved():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=100, tests_failed=1,
               now="2026-11-20T00:00:00Z")
    record_run(runs, commit="bbbbbbb", tests_passed=120, tests_failed=0,
               now="2026-11-21T00:00:00Z")
    summary = summarize_runs(runs)
    assert summary["latest"]["commit"] == "bbbbbbb"
    assert summary["previous"]["commit"] == "aaaaaaa"
    assert summary["delta"]["tests_passed"] == 20
    assert summary["delta"]["tests_failed"] == -1
    assert summary["green"] is True
    assert summary["weights_changed"] is False
    assert summary["method"] == "content_free_scoreboard_v1"
    assert summary["runs"] == 2
