"""Hidden tests for research_queue.ResearchQueue.run_approved limit overflow.

Defect: run_approved() converts limit with int(limit) inside try/except
(TypeError, ValueError). float("inf") and float("-inf") raise OverflowError
from int(), escaping the documented ResearchQueueError("limit must be an
integer") and doing so before the queue is touched.
"""
from __future__ import annotations

import pytest

from atomzero.research_queue import ResearchQueue, ResearchQueueError


def _page(*args):
    return [{"source": "https://example.test/a", "title": "A",
             "chunks": 1, "preview": "A preview"}]


def _approved_queue(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("Ankara", lang="en", pages=1)
    queue.approve(item["id"])
    return queue, item["id"]


def test_run_approved_inf_limit_raises_research_queue_error(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    calls = []

    def fetcher(*args):
        calls.append(args)
        return _page(*args)

    with pytest.raises(ResearchQueueError, match="limit must be an integer"):
        queue.run_approved(object(), limit=float("inf"), fetcher=fetcher)
    assert calls == []
    row = queue.list()[0]
    assert row["status"] == "approved"
    assert row.get("started_at", "") == ""


def test_run_approved_negative_inf_limit_raises_research_queue_error(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    calls = []

    def fetcher(*args):
        calls.append(args)
        return _page(*args)

    with pytest.raises(ResearchQueueError, match="limit must be an integer"):
        queue.run_approved(object(), limit=float("-inf"), fetcher=fetcher)
    assert calls == []
    assert queue.list()[0]["status"] == "approved"


def test_run_approved_inf_limit_does_not_mark_item_running(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    with pytest.raises(ResearchQueueError, match="limit must be an integer"):
        queue.run_approved(object(), limit=float("inf"), fetcher=_page)
    row = queue.list()[0]
    assert row["status"] == "approved"
    assert row.get("started_at", "") == ""
    assert "run_id" not in row


def test_control_nan_limit_raises_research_queue_error(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    with pytest.raises(ResearchQueueError, match="limit must be an integer"):
        queue.run_approved(object(), limit=float("nan"), fetcher=_page)
    assert queue.list()[0]["status"] == "approved"


def test_control_string_and_none_limits_rejected(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    for bad in ("abc", None):
        with pytest.raises(ResearchQueueError, match="limit must be an integer"):
            queue.run_approved(object(), limit=bad, fetcher=_page)
    assert queue.list()[0]["status"] == "approved"


def test_control_valid_limit_runs_approved_item(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    rows = queue.run_approved(object(), limit=1, fetcher=_page)
    assert len(rows) == 1
    assert rows[0]["status"] == "done"
    assert queue.list()[0]["status"] == "done"


def test_control_zero_limit_clamped_to_one(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    rows = queue.run_approved(object(), limit=0, fetcher=_page)
    assert len(rows) == 1
    assert rows[0]["status"] == "done"


def test_control_pending_item_not_run(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("Ankara")
    calls = []

    def fetcher(*args):
        calls.append(args)
        return _page(*args)

    assert queue.run_approved(object(), limit=1, fetcher=fetcher) == []
    assert calls == []
    assert queue.list()[0]["id"] == item["id"]
    assert queue.list()[0]["status"] == "pending"


def test_control_missing_docs_checked_before_limit(tmp_path):
    queue, _ = _approved_queue(tmp_path)
    with pytest.raises(ResearchQueueError,
                       match="no document memory configured"):
        queue.run_approved(None, limit=float("inf"), fetcher=_page)
    assert queue.list()[0]["status"] == "approved"


def test_control_large_limit_clamped_to_five(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    for index in range(6):
        item = queue.add(f"Topic {index}")
        queue.approve(item["id"])
    rows = queue.run_approved(object(), limit=99, fetcher=_page)
    assert len(rows) == 5
    assert all(row["status"] == "done" for row in rows)
