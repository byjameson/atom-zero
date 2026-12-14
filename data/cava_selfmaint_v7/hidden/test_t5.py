import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.tool_registry import ToolRegistry, names_by_status


def test_names_by_status():
    registry = ToolRegistry([
        {"name": "b", "status": "rejected"},
        {"name": "a", "status": "accepted"},
        {"name": "c"},
    ])
    assert names_by_status(registry, "accepted") == ["a", "c"]
    assert names_by_status(registry, "rejected") == ["b"]
    assert names_by_status(registry, "other") == []


def test_empty():
    assert names_by_status(ToolRegistry([]), "accepted") == []
