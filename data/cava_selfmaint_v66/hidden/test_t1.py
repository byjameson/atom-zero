import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.research_queue import ResearchQueue


def _queue_with_approved(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("Ankara")
    queue.approve(item["id"])
    return queue, item["id"]


def _flaky_save(queue):
    original = queue._save
    calls = {"n": 0}

    def save():
        calls["n"] += 1
        if calls["n"] == 1:
            return original()
        raise OSError("disk full")

    return save


def test_run_approved_done_save_failure_rolls_back(tmp_path, monkeypatch):
    queue, item_id = _queue_with_approved(tmp_path)
    monkeypatch.setattr(queue, "_save", _flaky_save(queue))

    def empty_fetcher(*args, **kwargs):
        return []

    with pytest.raises(OSError):
        queue.run_approved(object(), fetcher=empty_fetcher)
    in_memory = copy.deepcopy(queue.items)
    queue._reload()
    assert in_memory == queue.items
    assert queue.items[0]["id"] == item_id
    assert queue.items[0]["status"] == "running"
    assert queue.items[0]["error"] == ""


def test_run_approved_success_marks_done_and_persists(tmp_path):
    queue, item_id = _queue_with_approved(tmp_path)
    results = queue.run_approved(
        object(), fetcher=lambda docs, topic, lang, pages: [])
    assert len(results) == 1
    assert results[0]["id"] == item_id
    assert results[0]["status"] == "done"
    reloaded = ResearchQueue(queue.path)
    assert reloaded.list()[0]["status"] == "done"
