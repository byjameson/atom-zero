import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import blocked_tasks

RECORDS = [
    {"id": "b", "value": "second", "state": "blocked"},
    {"id": "a", "value": "first", "state": "blocked"},
    {"id": "c", "value": "open", "state": "open"},
    {"id": "d", "value": "missing"},
    {"id": "e", "value": "inprogress", "state": "in_progress"},
]


def test_blocked_only_and_sorted():
    assert blocked_tasks(RECORDS) == ["first", "second"]


def test_blocked_empty():
    assert blocked_tasks([]) == []
    assert blocked_tasks([{"id": "x", "value": "open", "state": "open"}]) == []
