import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import in_progress_tasks


def test_mixed_states_sorted_by_id():
    records = [
        {"id": "r3", "value": "third", "state": "in_progress"},
        {"id": "r1", "value": "first", "state": "in_progress"},
        {"id": "r2", "value": "second", "state": "open"},
        {"id": "r4", "value": "fourth"},
        {"id": "r5", "value": "fifth", "state": "IN_PROGRESS"},
    ]
    assert in_progress_tasks(records) == ["first", "third"]


def test_empty():
    assert in_progress_tasks([]) == []
