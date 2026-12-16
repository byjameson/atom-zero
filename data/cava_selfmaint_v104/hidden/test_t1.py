import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.skills import SkillRegistry, execute_chain


def _registry():
    return SkillRegistry([
        {"name": "first", "prompt": "A: {query}", "use_context": False,
         "provider": False},
        {"name": "second", "prompt": "B {query} | prev: {previous}",
         "use_context": False, "provider": False},
        {"name": "plain", "prompt": "C: {query}", "use_context": False,
         "provider": False},
    ])


def test_later_step_query_placeholder_uses_previous_with_previous_prompt():
    result = execute_chain(
        _registry(),
        [{"name": "first", "query": "hello"},
         {"name": "second", "query": "Reuse: {previous}"}],
        "start")
    step = result["steps"][1]
    assert step["query"] == "Reuse: A: hello"
    assert "Reuse: A: hello" in step["reply"]


def test_no_carry_strips_previous_placeholder_from_query():
    result = execute_chain(
        _registry(),
        [{"name": "first", "query": "hello"},
         {"name": "second", "query": "Reuse: {previous}"}],
        "start", carry_context=False)
    step = result["steps"][1]
    assert step["query"].strip() == "Reuse:"
    assert "A: hello" not in step["reply"]
    assert "{previous}" not in step["query"]


def test_chain_appends_previous_without_placeholder_in_query():
    result = execute_chain(
        _registry(),
        [{"name": "first", "query": "hello"},
         {"name": "plain", "query": "next"}],
        "start")
    step = result["steps"][1]
    assert "Previous step (first) output:" in step["query"]
    assert "A: hello" in step["query"]
    assert step["reply"].startswith("C: next")
