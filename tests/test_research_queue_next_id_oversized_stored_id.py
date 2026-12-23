"""Hidden audit61 tests 4/4: ResearchQueue._next_id oversized stored ids.

Target: atomzero/research_queue.py::ResearchQueue._next_id(). Stored queue ids
are matched with r"r(\\d+)" and converted with int() without protection. A
persisted queue containing an id with more than Python's integer-string digit
limit (for example "r" followed by 5000 digits) makes int() raise ValueError,
so add() cannot allocate a new id and crashes instead of treating that stored
id as unusable metadata. Oversized numeric ids must be ignored when choosing
the next id (like other non-matching ids), while normal r<N> ids keep their
existing 4-digit formatting behavior.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.research_queue import ResearchQueue, ResearchQueueError


HUGE_ID = "r" + "9" * 5000
HUGE_ZERO_ID = "r" + "0" * 5000


def _seed(path, items):
    path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return ResearchQueue(path)


def _item(item_id, topic="stored topic", status="pending"):
    return {"id": item_id, "topic": topic, "status": status, "lang": "en",
            "kind": "research", "max_pages": 2}


# ---------------------------------------------------------------- defects

def test_defect_add_after_oversized_stored_id_does_not_raise(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item(HUGE_ID, "old topic")])
    added = queue.add("brand new topic")
    assert added["id"] == "r0001"
    assert added["topic"] == "brand new topic"


def test_defect_next_id_ignores_oversized_stored_id(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item(HUGE_ID, "old topic")])
    assert queue._next_id() == "r0001"


def test_defect_oversized_id_with_valid_ids_uses_highest_valid(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [
        _item(HUGE_ID, "oversized"),
        _item("r0002", "valid two"),
        _item("r0007", "valid seven"),
        _item("rqueue", "not numeric"),
        _item(None, "missing id"),
        _item(5, "integer id"),
        _item("R0009", "uppercase"),
    ])
    added = queue.add("fresh topic")
    assert added["id"] == "r0008"
    ids = [item["id"] for item in ResearchQueue(path).list()]
    assert "r0008" in ids
    assert HUGE_ID in ids


def test_defect_leading_zero_oversized_id_is_skipped(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item(HUGE_ZERO_ID), _item("r0004")])
    assert queue.add("another topic")["id"] == "r0005"


def test_defect_multiple_oversized_ids_are_skipped(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [
        _item("r" + "1" * 4500),
        _item("r" + "8" * 6000),
        _item("r0010"),
    ])
    assert queue.add("post many")["id"] == "r0011"


def test_defect_next_id_after_add_remains_usable(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item(HUGE_ID)])
    first = queue.add("first new")
    assert first["id"] == "r0001"
    assert queue._next_id() == "r0002"
    second = queue.add("second new")
    assert second["id"] == "r0002"


def test_defect_oversized_id_persists_new_item(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item(HUGE_ID, "old topic")])
    queue.add("saved topic")
    reopened = ResearchQueue(path)
    topics = {item.get("topic"): item.get("id") for item in reopened.list()}
    assert topics["old topic"] == HUGE_ID
    assert topics["saved topic"] == "r0001"


# ---------------------------------------------------------------- controls

def test_control_empty_queue_next_id_and_add(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    assert queue._next_id() == "r0001"
    assert queue.add("first topic")["id"] == "r0001"


def test_control_valid_ids_increment_highest(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item("r0001"), _item("r0007"), _item("r0003")])
    assert queue._next_id() == "r0008"
    assert queue.add("next topic")["id"] == "r0008"


def test_control_nonmatching_ids_are_ignored(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [
        _item("rx"), _item("123"), _item("r"), _item(""), _item(None),
        _item(12), _item("R0009"), _item("r-3"), _item("r 4"),
    ])
    assert queue._next_id() == "r0001"
    assert queue.add("topic")["id"] == "r0001"


def test_control_five_digit_id_formatting_unchanged(tmp_path):
    path = tmp_path / "queue.json"
    queue = _seed(path, [_item("r12345")])
    assert queue._next_id() == "r12346"


def test_control_duplicate_topic_still_rejected(tmp_path):
    queue = ResearchQueue(tmp_path / "queue.json")
    queue.add("Ankara")
    with pytest.raises(ResearchQueueError, match="already"):
        queue.add("  ankara  ")
    assert len(ResearchQueue(tmp_path / "queue.json").list()) == 1


def test_control_reopen_queue_next_id(tmp_path):
    path = tmp_path / "queue.json"
    queue = ResearchQueue(path)
    queue.add("one")
    queue.add("two")
    reopened = ResearchQueue(path)
    assert reopened._next_id() == "r0003"
