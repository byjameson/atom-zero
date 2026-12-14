import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.scoreboard import green_commits, record_run


def test_green_sorted_by_at():
    runs = []
    record_run(runs, commit="aaaaaaa", tests_passed=1, tests_failed=0,
               now="2026-01-02T00:00:00Z")
    record_run(runs, commit="bbbbbbb", tests_passed=1, tests_failed=2,
               now="2026-01-01T00:00:00Z")
    record_run(runs, commit="ccccccc", tests_passed=1, tests_failed=0,
               now="2026-01-01T00:00:00Z")
    assert green_commits(runs) == ["ccccccc", "aaaaaaa"]


def test_tie_and_empty():
    runs = []
    record_run(runs, commit="bbbbbbb", tests_passed=1,
               now="2026-01-01T00:00:00Z")
    record_run(runs, commit="aaaaaaa", tests_passed=1,
               now="2026-01-01T00:00:00Z")
    assert green_commits(runs) == ["aaaaaaa", "bbbbbbb"]
    assert green_commits([]) == []


def test_invalid_raises():
    with pytest.raises(ValueError):
        green_commits([{"bad": 1}])
