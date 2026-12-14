import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.accepted_tools import load_tools, tool_manifest


def _payload():
    path = REPO / "src" / "atomzero" / "accepted_tools.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_default():
    rows = tool_manifest()
    assert isinstance(rows, list)
    assert len(rows) == 8
    names = [row["name"] for row in rows]
    assert names == sorted(names)
    assert all(set(row) == {"name", "version"} for row in rows)


def test_manifest_versions_match_registry():
    by_function = {item["function"]: item for item in _payload()["tools"]}
    tools = load_tools()
    for row in tool_manifest(tools):
        functions = [fn for fn, item in by_function.items()
                     if item["name"] == row["name"]]
        assert functions
        item = by_function[functions[0]]
        assert row["version"] == int(item["version"])


def test_manifest_subset_and_empty():
    tools = load_tools()
    names = sorted(tools)[:2]
    subset = {name: tools[name] for name in names}
    rows = tool_manifest(subset)
    assert len(rows) == 2
    assert {row["name"] for row in rows} == {
        tools[name]["name"] for name in names}
    assert tool_manifest({}) == []
