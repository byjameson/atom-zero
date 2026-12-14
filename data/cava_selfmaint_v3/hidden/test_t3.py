import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.cava_agent import CavaAgent


def _memory():
    agent = CavaAgent()
    first = agent.memory.add_record(
        "default", "constraint", "c1", "no publish before seed 3")
    second = agent.memory.add_record(
        "default", "constraint", "c2", "keep tests green")
    agent.memory.transition(first, "superseded")
    return agent, first, second


def test_active_constraints_only():
    agent, first, second = _memory()
    assert agent.memory.pending_constraints("default") == ["keep tests green"]
    assert agent.pending_constraints() == ["keep tests green"]


def test_pending_constraints_empty():
    agent = CavaAgent()
    assert agent.pending_constraints() == []
    assert agent.memory.pending_constraints("empty") == []


def test_ordering_by_id():
    agent = CavaAgent()
    ids = {}
    for key, value in (("c1", "first rule"), ("c2", "second rule")):
        ids[key] = agent.memory.add_record("default", "constraint", key, value)
    expected = [value for value, _ in sorted(
        [("first rule", ids["c1"]), ("second rule", ids["c2"])],
        key=lambda pair: pair[1])]
    assert agent.pending_constraints() == expected
