import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import due_dates


def test_list_tags_sorted_unique():
    record = {"id": "r1", "value": "x", "tags": [
        "due:2026-01-02", "priority:high", "due:2026-01-01",
        "due:2026-01-02"]}
    assert due_dates(record) == ["2026-01-01", "2026-01-02"]


def test_json_string_and_invalid():
    assert due_dates({"tags": '["due:2026-02-01", "due:bad", "x"]'}) == [
        "2026-02-01"]
    assert due_dates({"tags": ["due:not-a-date"]}) == []


def test_empty():
    assert due_dates({}) == []
    assert due_dates({"tags": []}) == []
