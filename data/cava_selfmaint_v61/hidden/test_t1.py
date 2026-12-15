import copy
import json
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.research_queue import ResearchQueue


def _queue_with_stale_running(tmp_path):
    path = tmp_path / "queue.json"
    queue = ResearchQueue(path)
    item = queue.add("Ankara")
    queue.approve(item["id"])
    data = json.loads(path.read_text(encoding="utf-8"))
    data[0]["status"] = "running"
    data[0]["started_at"] = time.strftime(
        "%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 7200))
    path.write_text(json.dumps(data), encoding="utf-8")
    queue._reload()
    return queue, item["id"]


def test_recover_stale_save_failure_rolls_back(tmp_path, monkeypatch):
    queue, item_id = _queue_with_stale_running(tmp_path)
    before = copy.deepcopy(queue.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(queue, "_save", boom)
    with pytest.raises(OSError):
        queue.recover_stale_running(60)
    assert queue.items == before
    queue._reload()
    assert queue.items == before


def test_recover_stale_success_persists(tmp_path):
    queue, item_id = _queue_with_stale_running(tmp_path)
    assert queue.recover_stale_running(60) == [item_id]
    recovered = queue.list()[0]
    assert recovered["status"] == "approved"
    assert "recovered" in recovered["error"]
    reloaded = ResearchQueue(queue.path)
    assert reloaded.list()[0]["status"] == "approved"


def test_recover_fresh_running_does_not_save(tmp_path, monkeypatch):
    path = tmp_path / "queue.json"
    queue = ResearchQueue(path)
    item = queue.add("Ankara")
    queue.approve(item["id"])
    data = json.loads(path.read_text(encoding="utf-8"))
    data[0]["status"] = "running"
    data[0]["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    path.write_text(json.dumps(data), encoding="utf-8")
    queue._reload()
    monkeypatch.setattr(
        queue, "_save", lambda: (_ for _ in ()).throw(OSError("unexpected")))
    assert queue.recover_stale_running(3600) == []
