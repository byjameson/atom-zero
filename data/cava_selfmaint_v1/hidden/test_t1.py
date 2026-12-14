import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.accepted_tools import describe_tools, load_tools
from atomzero.tool_registry import code_sha256


def _payload():
    path = REPO / "src" / "atomzero" / "accepted_tools.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_describe_default_registry():
    rows = describe_tools()
    assert isinstance(rows, list)
    assert len(rows) == 8
    names = [row["name"] for row in rows]
    assert names == sorted(names)
    assert all(
        set(row) == {"name", "function", "version", "code_sha256"}
        for row in rows
    )


def test_describe_fields_match_registry():
    by_function = {item["function"]: item
                   for item in _payload()["tools"]}
    for row in describe_tools():
        item = by_function[row["function"]]
        assert row["name"] == item["name"]
        assert row["version"] == int(item["version"])
        assert row["code_sha256"] == code_sha256(str(item["code"]))


def test_describe_subset_and_empty():
    tools = load_tools()
    functions = sorted(tools)[:2]
    subset = {name: tools[name] for name in functions}
    rows = describe_tools(subset)
    assert len(rows) == 2
    assert {row["function"] for row in rows} == set(functions)
    assert [row["name"] for row in rows] == sorted(row["name"] for row in rows)
    assert describe_tools({}) == []
