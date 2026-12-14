import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.accepted_tools import load_tools, tool_functions


def test_default_eight_functions():
    tools = load_tools()
    assert len(tools) == 8
    assert tool_functions() == sorted(tools)


def test_subset_is_sorted():
    tools = load_tools()
    names = sorted(tools)[:3]
    subset = {name: tools[name] for name in names}
    result = tool_functions(subset)
    assert result == names
    assert result == sorted(result)


def test_empty_mapping():
    assert tool_functions({}) == []
