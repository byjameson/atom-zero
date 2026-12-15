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


def test_run_approved_selection_save_failure_rolls_back(tmp_path, monkeypatch):
    queue, item_id = _queue_with_approved(tmp_path)
    before = copy.deepcopy(queue.items)

    def boom():
        raise OSError("disk full")

    called = []
    monkeypatch.setattr(queue, "_save", boom)
    with pytest.raises(OSError):
        queue.run_approved(object(), fetcher=lambda *a, **k: called.append(1) or [])
    assert queue.items == before
    assert called == []
    queue._reload()
    assert queue.items == before


def test_run_approved_success_marks_item_done(tmp_path):
    queue, item_id = _queue_with_approved(tmp_path)
    results = queue.run_approved(
        object(), fetcher=lambda docs, topic, lang, pages: [])
    assert len(results) == 1
    assert results[0]["id"] == item_id
    assert results[0]["status"] == "done"
    reloaded = ResearchQueue(queue.path)
    assert reloaded.list()[0]["status"] == "done"
