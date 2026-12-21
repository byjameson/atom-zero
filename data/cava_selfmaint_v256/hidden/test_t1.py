"""Hidden tests for ChatHuman.import_memory non-object entry validation."""
from __future__ import annotations

import copy

import pytest

from atomzero.chat_human import ChatHuman


def _seeded(tmp_path):
    memory = tmp_path / "memory.json"
    human = ChatHuman(memory)
    human.add_fact("name", "Ada")
    human.add_task("keep me")
    return human, memory


@pytest.mark.parametrize("key,bad", [
    ("facts", "corrupt"),
    ("episodes", 123),
    ("tasks", None),
])
def test_import_memory_rejects_non_object_entries(tmp_path, key, bad):
    human, memory = _seeded(tmp_path)
    before_data = copy.deepcopy(human.data)
    before_file = memory.read_text(encoding="utf-8")
    payload = {"facts": [], "episodes": [], "tasks": []}
    payload[key] = [bad]
    with pytest.raises(ValueError, match=f"{key} entries must be objects"):
        human.import_memory(payload)
    assert human.data == before_data
    assert memory.read_text(encoding="utf-8") == before_file


def test_import_memory_rejects_mixed_valid_and_invalid_entries(tmp_path):
    human, memory = _seeded(tmp_path)
    before_data = copy.deepcopy(human.data)
    before_file = memory.read_text(encoding="utf-8")
    payload = {
        "facts": [{"key": "name", "value": "Grace"}, "corrupt"],
        "episodes": [],
        "tasks": [],
    }
    with pytest.raises(ValueError, match="facts entries must be objects"):
        human.import_memory(payload)
    assert human.data == before_data
    assert memory.read_text(encoding="utf-8") == before_file


def test_import_memory_rejects_non_object_entry_in_otherwise_valid_list(
        tmp_path):
    human, memory = _seeded(tmp_path)
    before_data = copy.deepcopy(human.data)
    payload = {
        "facts": [],
        "episodes": [{"role": "user", "text": "hi"}, ["not", "an", "object"]],
        "tasks": [{"id": 2, "text": "demo", "status": "open"}],
    }
    with pytest.raises(ValueError, match="episodes entries must be objects"):
        human.import_memory(payload)
    assert human.data == before_data
    assert memory.read_text(encoding="utf-8") != ""


def test_control_valid_import_still_replaces_and_persists(tmp_path):
    human, memory = _seeded(tmp_path)
    payload = {
        "persona": {"name": "Tiny", "style": "warm"},
        "facts": [{"key": "name", "value": "Grace"}],
        "episodes": [{"role": "user", "text": "hello"}],
        "tasks": [{"id": 2, "text": "new task", "status": "open"}],
        "next_task": 3,
    }
    result = human.import_memory(payload)
    assert result == {"facts": 1, "episodes": 1, "tasks": 1}
    reloaded = ChatHuman(memory)
    assert reloaded.data["facts"] == [{"key": "name", "value": "Grace"}]
    assert reloaded.data["episodes"] == [{"role": "user", "text": "hello"}]
    assert reloaded.data["tasks"][0]["text"] == "new task"
    assert reloaded.data["next_task"] == 3


def test_control_non_list_field_still_rejected(tmp_path):
    human, memory = _seeded(tmp_path)
    before_file = memory.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="facts must be a list"):
        human.import_memory({"facts": "not-a-list"})
    assert memory.read_text(encoding="utf-8") == before_file


def test_control_too_large_field_still_rejected(tmp_path):
    human, memory = _seeded(tmp_path)
    with pytest.raises(ValueError, match="facts is too large"):
        human.import_memory({"facts": [{"key": "k", "value": "v"}] * 1001})
    assert human.data["tasks"][0]["text"] == "keep me"


def test_control_top_level_and_persona_behavior_unchanged(tmp_path):
    human, _memory = _seeded(tmp_path)
    with pytest.raises(ValueError, match="memory data must be an object"):
        human.import_memory("not-an-object")
    result = human.import_memory({})
    assert result == {"facts": 0, "episodes": 0, "tasks": 0}
    assert human.data["persona"]["name"] == "Tiny"
