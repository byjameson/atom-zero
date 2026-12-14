import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.cava_agent import CavaAgent


def _agent():
    agent = CavaAgent()
    agent.observe("user", "3. seed bitmeden yayınlama")
    agent.observe("user", "artık yayınlayabilirsin")
    agent.memory.add_record(
        "default", "task", "t1", "bitir", state="open",
        tags=["priority:high", "due:2026-12-16"],
    )
    return agent


def test_summary_shape_and_totals():
    agent = _agent()
    summary = agent.memory_summary()
    assert set(summary) == {"session_id", "totals", "views", "ranked"}
    assert summary["session_id"] == "default"
    for record_type in ("task", "constraint", "decision", "preference", "fact"):
        assert set(summary["totals"][record_type]) == {"total", "active"}
    assert summary["totals"]["constraint"] == {"total": 1, "active": 0}
    assert summary["totals"]["decision"] == {"total": 1, "active": 1}
    assert summary["totals"]["task"] == {"total": 1, "active": 1}


def test_summary_views_and_ranking():
    agent = _agent()
    summary = agent.memory_summary()
    assert summary["views"]["constraints"] == []
    assert len(summary["views"]["decisions"]) == 1
    assert summary["views"]["todo"][0]["value"] == "bitir"
    assert summary["ranked"][0]["value"] == "bitir"
    assert agent.memory.type_totals("default") == summary["totals"]


def test_empty_session_summary():
    agent = CavaAgent()
    summary = agent.memory_summary()
    assert all(entry["total"] == 0 and entry["active"] == 0
               for entry in summary["totals"].values())
    assert summary["ranked"] == []
