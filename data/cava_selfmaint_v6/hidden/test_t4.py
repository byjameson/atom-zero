import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.tool_registry import ToolRegistry, status_counts


def test_counts():
    registry = ToolRegistry([
        {"status": "accepted"},
        {"status": "rejected"},
        {"status": "accepted"},
    ])
    assert status_counts(registry) == {"accepted": 2, "rejected": 1}


def test_empty_missing_and_unknown():
    assert status_counts(ToolRegistry([])) == {"accepted": 0, "rejected": 0}
    assert status_counts(ToolRegistry([{}, {"status": "other"}])) == {
        "accepted": 1, "rejected": 0}
