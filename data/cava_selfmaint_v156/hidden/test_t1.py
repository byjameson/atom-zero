import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.scoreboard import parse_aisc_summary


def test_inconsistent_aisc_summary_is_rejected():
    with pytest.raises(ValueError):
        parse_aisc_summary("summary: 16 specs, 10 pass, 2 fail")


def test_consistent_aisc_summary_is_accepted():
    assert parse_aisc_summary(
        "summary: 16 specs, 12 pass, 4 fail, 2 error") == {
        "aisc_passed": 12, "aisc_total": 16}
    assert parse_aisc_summary("summary: 16 specs, 14 pass, 2 fail") == {
        "aisc_passed": 14, "aisc_total": 16}
