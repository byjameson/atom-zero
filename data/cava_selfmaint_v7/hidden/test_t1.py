import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import ranked_values


def test_ranked_order():
    records = [
        {"id": "a", "value": "low", "state": "open",
         "tags": ["priority:low"], "valid_from": "2020-01-01T00:00:00"},
        {"id": "b", "value": "critical", "state": "open",
         "tags": ["priority:critical"], "valid_from": "2020-01-01T00:00:00"},
        {"id": "c", "value": "normal", "state": "open",
         "tags": ["priority:normal"], "valid_from": "2020-01-01T00:00:00"},
    ]
    assert ranked_values(records) == ["critical", "normal", "low"]


def test_empty():
    assert ranked_values([]) == []
