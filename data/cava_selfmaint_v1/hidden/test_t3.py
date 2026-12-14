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


def test_snapshot_shape_and_counts():
    agent = _agent()
    snapshot = agent.snapshot()
    assert set(snapshot) == {"session_id", "counts", "views", "ranked"}
    assert snapshot["session_id"] == "default"

    counts = snapshot["counts"]
    for record_type in ("task", "constraint", "decision", "preference", "fact"):
        assert set(counts[record_type]) == {"total", "active"}
    assert counts["constraint"] == {"total": 1, "active": 0}
    assert counts["decision"] == {"total": 1, "active": 1}
    assert counts["task"] == {"total": 1, "active": 1}


def test_snapshot_views_and_ranking():
    agent = _agent()
    snapshot = agent.snapshot()
    assert snapshot["views"]["constraints"] == []
    assert len(snapshot["views"]["decisions"]) == 1
    assert snapshot["views"]["todo"][0]["value"] == "bitir"
    assert snapshot["ranked"][0]["value"] == "bitir"
    assert agent.memory.counts("default") == snapshot["counts"]


def test_empty_session_snapshot():
    agent = CavaAgent()
    snapshot = agent.snapshot()
    assert all(entry["total"] == 0 and entry["active"] == 0
               for entry in snapshot["counts"].values())
    assert snapshot["ranked"] == []
