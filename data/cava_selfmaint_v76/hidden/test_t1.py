import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.research_queue import ResearchQueue


def _queue(tmp_path, name, started_at):
    path = tmp_path / f"{name}.json"
    item = {
        "id": "r0001",
        "topic": "Ankara",
        "status": "running",
        "lang": "en",
        "max_pages": 2,
        "kind": "research",
        "origin_id": "",
        "created": "2026-12-16T00:00:00",
        "approved_at": "2026-12-16T00:00:00",
        "started_at": started_at,
        "finished_at": "",
        "sources": [],
        "error": "",
    }
    path.write_text(json.dumps([item], indent=2), encoding="utf-8")
    return ResearchQueue(path)


def test_recent_iso_started_at_forms_are_not_recovered(tmp_path):
    now = datetime.now(timezone.utc)
    recent = (
        now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        (now - timedelta(seconds=30)).isoformat(),
        (now - timedelta(seconds=30)).astimezone(
            timezone(timedelta(hours=3))).isoformat(),
        (now - timedelta(seconds=10)).strftime(
            "%Y-%m-%dT%H:%M:%S.%fZ"),
    )
    for index, value in enumerate(recent):
        queue = _queue(tmp_path, f"recent-{index}", value)
        assert queue.recover_stale_running(3600) == []
        assert queue.list()[0]["status"] == "running"


def test_old_z_and_naive_local_recovery_still_work(tmp_path):
    now = datetime.now(timezone.utc)
    old_z = (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    queue = _queue(tmp_path, "old-z", old_z)
    assert queue.recover_stale_running(3600) == ["r0001"]
    item = queue.list()[0]
    assert item["status"] == "approved"
    assert item["started_at"] == ""
    assert "recovered" in item["error"]

    old_local = time.strftime(
        "%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 7200))
    queue = _queue(tmp_path, "old-local", old_local)
    assert queue.recover_stale_running(60) == ["r0001"]

    recent_local = time.strftime("%Y-%m-%dT%H:%M:%S")
    queue = _queue(tmp_path, "recent-local", recent_local)
    assert queue.recover_stale_running(3600) == []
    assert queue.list()[0]["status"] == "running"
