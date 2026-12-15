import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.research_queue import ResearchQueue, ResearchQueueError


def _queue(tmp_path):
    return ResearchQueue(tmp_path / "queue.json")


def test_add_save_failure_rolls_back(tmp_path, monkeypatch):
    queue = _queue(tmp_path)
    before = copy.deepcopy(queue.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(queue, "_save", boom)
    with pytest.raises(OSError):
        queue.add("topic one")
    assert queue.items == before


def test_add_success_duplicate_and_reload(tmp_path):
    queue = _queue(tmp_path)
    item = queue.add("topic one")
    assert item["status"] == "pending"
    reloaded = ResearchQueue(queue.path)
    assert [row["id"] for row in reloaded.items] == [item["id"]]
    with pytest.raises(ResearchQueueError):
        queue.add("topic one")


def test_add_validation_unchanged(tmp_path):
    queue = _queue(tmp_path)
    with pytest.raises(ResearchQueueError):
        queue.add("")
    assert queue.items == []
