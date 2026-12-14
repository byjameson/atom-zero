import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.cava_agent import CavaAgent
from atomzero.priority import due_tasks

NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)
RECORDS = [
    {"id": "b", "value": "later", "state": "open",
     "tags": ["due:2026-12-20"]},
    {"id": "a", "value": "sooner", "state": "open",
     "tags": ["due:2026-12-16"]},
    {"id": "c", "value": "bad", "state": "open",
     "tags": ["due:not-a-date"]},
    {"id": "d", "value": "none", "state": "open", "tags": []},
    {"id": "e", "value": "json", "state": "open",
     "tags": '["due:2026-12-18"]'},
    {"id": "f", "value": "earliest", "state": "open",
     "tags": ["due:2026-12-20", "due:2026-12-15"]},
]


def test_due_tasks_order_and_fields():
    rows = due_tasks(RECORDS, now=NOW)
    assert [row["record"]["id"] for row in rows] == ["f", "a", "e", "b"]
    assert all(set(row) == {"record", "due", "days"} for row in rows)
    assert rows[0]["due"] == "2026-12-15"
    assert rows[0]["days"] == 1.0
    assert rows[1]["days"] == 2.0
    assert all(isinstance(row["days"], float) for row in rows)
    assert [row["record"]["id"] for row in rows] == \
        [row["record"]["id"] for row in due_tasks(RECORDS, now=NOW)]


def test_agent_due_tasks():
    agent = CavaAgent()
    agent.memory.add_record(
        "default", "task", "t1", "first", state="open",
        tags=["due:2026-12-17"])
    agent.memory.add_record(
        "default", "task", "t2", "second", state="open",
        tags=["due:2026-12-15"])
    rows = agent.due_tasks()
    assert [row["record"]["value"] for row in rows] == ["second", "first"]
    assert agent.due_tasks("empty") == []
