import json
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.chat_human import ChatHuman


def _chat(tmp_path):
    return ChatHuman(memory_path=tmp_path / "mem.json")


def test_set_task_priority_result_is_independent(tmp_path):
    chat = _chat(tmp_path)
    tid = chat.add_task("demo")
    result = chat.set_task_priority(tid, "high")
    result["priority"] = "LOW"
    result["text"] = "mutated"
    stored = chat.data["tasks"][0]
    assert stored["priority"] == "high"
    assert stored["text"] == "demo"


def test_set_task_tags_result_is_independent(tmp_path):
    chat = _chat(tmp_path)
    tid = chat.add_task("demo")
    result = chat.set_task_tags(tid, ["a", "b"])
    result["tags"].append("leak")
    assert chat.data["tasks"][0]["tags"] == ["a", "b"]


def test_reschedule_result_is_independent(tmp_path):
    chat = _chat(tmp_path)
    tid = chat.add_task("demo")
    result = chat.reschedule_task(tid, "in 3 days")
    expected = (date.today() + timedelta(days=3)).isoformat()
    assert result["due"] == expected
    result["due"] = "1999-01-01"
    assert chat.data["tasks"][0]["due"] == expected


def test_caller_mutation_is_not_persisted(tmp_path):
    path = tmp_path / "mem.json"
    chat = ChatHuman(memory_path=path)
    tid = chat.add_task("demo")
    result = chat.set_task_priority(tid, "high")
    result["priority"] = "LOW"
    chat.add_task("second")
    stored = json.loads(path.read_text(encoding="utf-8"))
    task = next(item for item in stored["tasks"] if item["id"] == tid)
    assert task["priority"] == "high"


def test_missing_and_invalid_inputs_unchanged(tmp_path):
    chat = _chat(tmp_path)
    tid = chat.add_task("demo")
    assert chat.set_task_priority(999, "high") is None
    assert chat.set_task_tags(999, ["a"]) is None
    assert chat.reschedule_task(999, "tomorrow") is None
    try:
        chat.set_task_priority(tid, "urgent")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid priority must raise")
    try:
        chat.reschedule_task(tid, "not-a-date")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid due must raise")


def test_updated_fields_are_visible(tmp_path):
    chat = _chat(tmp_path)
    tid = chat.add_task("demo")
    priority = chat.set_task_priority(tid, "low")
    tags = chat.set_task_tags(tid, ["x"])
    due = chat.reschedule_task(tid, "2026-06-01")
    assert priority["id"] == tid and priority["priority"] == "low"
    assert tags["tags"] == ["x"]
    assert due["due"] == "2026-06-01"
    assert due["rescheduled"]
