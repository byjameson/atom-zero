import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import delete_task_tag


def test_failed_delete_leaves_tasks_unmodified():
    data = {"tasks": [
        {"id": "not-an-int", "text": "keep", "status": "open",
         "tags": ["work", "home"]},
    ]}
    with pytest.raises(ValueError, match="'work' is not used"):
        delete_task_tag(data, "work")
    assert data["tasks"][0]["tags"] == ["work", "home"]
    assert "tag_removed" not in data["tasks"][0]
    assert "tag_delete_undo" not in data
    assert "tag_audit" not in data


def test_successful_delete_still_updates_every_tagged_task():
    data = {"tasks": [
        {"id": 1, "text": "a", "status": "open", "tags": ["work", "home"]},
        {"id": "bad", "text": "b", "status": "open", "tags": ["work"]},
        {"id": 2, "text": "c", "status": "done", "tags": ["home"]},
    ]}
    result = delete_task_tag(data, "work")
    assert result == {
        "tag": "work",
        "updated": 1,
        "task_ids": [1],
        "undo_available": True,
    }
    assert data["tasks"][0]["tags"] == ["home"]
    assert data["tasks"][1]["tags"] == []
    assert data["tasks"][2]["tags"] == ["home"]
    assert data["tag_delete_undo"]["tasks"] == [
        {"id": 1, "tags": ["work", "home"]}]
    audit = data["tag_audit"][-1]
    assert audit["action"] == "delete_tag"
    assert audit["updated"] == 1
    assert audit["open"] == 2
    assert audit["done"] == 0
