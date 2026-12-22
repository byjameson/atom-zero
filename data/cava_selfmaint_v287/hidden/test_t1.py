"""Hidden tests for ChatHuman.add_task duplicate task IDs.

Defect: ChatHuman.add_task trusts the persisted next_task counter verbatim.
After import_memory() of a payload whose tasks exist but next_task is omitted
or stale (import_memory defaults next_task to 1 and does not recompute), or a
hand-edited memory file with stale next_task, add_task returns an ID that
already belongs to an existing task, corrupting task identity for
complete/delete/priority/tag operations.
"""
from __future__ import annotations

import json

from atomzero.chat_human import ChatHuman


def _persona():
    return {"name": "Tiny", "style": "warm, concise, curious"}


def test_add_task_after_import_without_next_task_does_not_duplicate_id(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.import_memory({
        "tasks": [{"id": 1, "text": "existing", "status": "open"}],
    })
    assert human.data["next_task"] == 1
    new_id = human.add_task("new task")
    ids = [task["id"] for task in human.data["tasks"]]
    assert new_id == 2
    assert ids == [1, 2]
    assert human.data["next_task"] == 3


def test_add_task_uses_max_existing_id_when_next_task_is_stale(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.import_memory({
        "tasks": [
            {"id": 1, "text": "one", "status": "open"},
            {"id": 5, "text": "five", "status": "open"},
        ],
        "next_task": 2,
    })
    new_id = human.add_task("another")
    assert new_id == 6
    assert [task["id"] for task in human.data["tasks"]] == [1, 5, 6]
    assert human.data["next_task"] == 7


def test_add_task_from_persisted_stale_memory_file(tmp_path):
    path = tmp_path / "memory.json"
    path.write_text(json.dumps({
        "persona": _persona(),
        "facts": [],
        "episodes": [],
        "tasks": [{"id": 2, "text": "old", "status": "open"}],
        "next_task": 1,
    }), encoding="utf-8")
    human = ChatHuman(path)
    new_id = human.add_task("fresh")
    assert new_id == 3
    assert sorted(task["id"] for task in human.data["tasks"]) == [2, 3]
    assert human.data["next_task"] == 4


def test_add_task_supports_string_ids_and_skips_malformed_tasks(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.import_memory({
        "tasks": [
            {"id": "4", "text": "string id", "status": "open"},
            {"id": "bad", "text": "bad id", "status": "open"},
            {"text": "missing id", "status": "open"},
        ],
    })
    new_id = human.add_task("after string")
    assert new_id == 5
    assert new_id not in (4,)
    assert human.data["next_task"] == 6


def test_add_task_recovers_from_non_integer_next_task(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.data["next_task"] = "oops"
    new_id = human.add_task("recover")
    assert new_id == 1
    assert human.data["next_task"] == 2


def test_control_high_next_task_is_preserved(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.import_memory({
        "tasks": [{"id": 1, "text": "one", "status": "open"}],
        "next_task": 10,
    })
    new_id = human.add_task("ten")
    assert new_id == 10
    assert human.data["next_task"] == 11
    assert [task["id"] for task in human.data["tasks"]] == [1, 10]


def test_control_fresh_and_sequential_add_task(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    assert human.add_task("first") == 1
    assert human.add_task("second") == 2
    assert human.data["next_task"] == 3
    assert [task["id"] for task in human.data["tasks"]] == [1, 2]


def test_control_import_empty_tasks_still_starts_at_one(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.import_memory({})
    assert human.data["next_task"] == 1
    assert human.add_task("first") == 1
