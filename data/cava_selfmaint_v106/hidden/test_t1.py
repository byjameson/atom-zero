import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.contradictions import date_matches


def test_impossible_iso_calendar_dates_are_rejected():
    assert date_matches("The deadline is 2024-02-31.") == []
    assert date_matches("The deadline is 2023-02-29.") == []
    assert date_matches("The deadline is 2024-04-31.") == []


def test_impossible_named_month_dates_are_rejected():
    assert date_matches("The deadline is February 31, 2024.") == []
    assert date_matches("The deadline is 31 April 2024.") == []


def test_valid_calendar_dates_are_still_reported():
    assert [item["date"] for item in
            date_matches("The leap day is 2024-02-29.")] == ["2024-02-29"]
    assert [item["date"] for item in
            date_matches("The meeting is 2024-12-31.")] == ["2024-12-31"]
    assert [item["date"] for item in
            date_matches("The meeting is 31 December 2023.")] == ["2023-12-31"]
