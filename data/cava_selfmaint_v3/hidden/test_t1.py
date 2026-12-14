import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.accepted_tools import load_tools, tool_versions


def test_versions_default():
    assert tool_versions() == {9: 8}


def test_versions_subset():
    tools = load_tools()
    names = sorted(tools)[:2]
    subset = {name: tools[name] for name in names}
    assert tool_versions(subset) == {9: 2}


def test_versions_empty():
    assert tool_versions({}) == {}
