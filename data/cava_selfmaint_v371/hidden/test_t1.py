"""Hidden tests for feedback.FeedbackStore._next_id malformed stored IDs.

Defect: _next_id treats ``value[1:].isdigit()`` as proof that int() will
succeed. Unicode digit-like characters (for example superscript digits) pass
isdigit() but fail int(), and digit strings beyond Python's integer-string
conversion limit raise ValueError. Such a persisted ID makes every add() fail
instead of being skipped when computing the next ID.
"""
from __future__ import annotations

import json

import pytest

from atomzero.feedback import FeedbackError, FeedbackStore

HUGE = "f" + "9" * 5000


def _store(tmp_path, name, entries):
    path = tmp_path / name
    path.write_text(json.dumps(entries), encoding="utf-8")
    return FeedbackStore(path)


def test_add_skips_huge_numeric_stored_id(tmp_path):
    store = _store(tmp_path, "huge.json", [
        {"id": HUGE, "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0001"


def test_add_skips_huge_zero_padded_stored_id(tmp_path):
    store = _store(tmp_path, "zeros.json", [
        {"id": "f" + "0" * 5000, "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0001"


def test_add_skips_superscript_stored_id(tmp_path):
    store = _store(tmp_path, "superscript.json", [
        {"id": "f²", "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0001"


def test_add_skips_circled_digit_stored_id(tmp_path):
    store = _store(tmp_path, "circled.json", [
        {"id": "f①", "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0001"


def test_add_continues_after_huge_id_using_normal_id(tmp_path):
    store = _store(tmp_path, "huge_normal.json", [
        {"id": HUGE, "status": "pending"},
        {"id": "f0002", "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0003"


def test_add_continues_after_unicode_id_using_normal_id(tmp_path):
    store = _store(tmp_path, "unicode_normal.json", [
        {"id": "f²", "status": "pending"},
        {"id": "f0009", "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0010"


def test_add_with_multiple_malformed_ids_returns_safe_id(tmp_path):
    store = _store(tmp_path, "multiple.json", [
        {"id": HUGE, "status": "pending"},
        {"id": "f²", "status": "pending"},
        {"id": "f①", "status": "pending"},
        {"id": "f0004", "status": "pending"},
    ])
    added = store.add("hello", "Hi", rating=1)
    assert added["id"] == "f0005"


def test_add_persists_and_reloads_after_skipping_malformed_id(tmp_path):
    path = tmp_path / "persist.json"
    path.write_text(json.dumps([
        {"id": HUGE, "status": "pending"},
    ]), encoding="utf-8")
    store = FeedbackStore(path)
    first = store.add("hello", "Hi", rating=1)
    assert first["id"] == "f0001"
    reloaded = FeedbackStore(path)
    assert [item["id"] for item in reloaded.list()] == [HUGE, "f0001"]
    second = reloaded.add("again", "Sure", rating=1)
    assert second["id"] == "f0002"


def test_control_empty_store_starts_at_f0001(tmp_path):
    store = _store(tmp_path, "empty.json", [])
    assert store.add("hello", "Hi", rating=1)["id"] == "f0001"


def test_control_normal_numeric_sequence_continues(tmp_path):
    store = _store(tmp_path, "normal.json", [
        {"id": "f0001", "status": "pending"},
        {"id": "f0009", "status": "pending"},
    ])
    assert store.add("hello", "Hi", rating=1)["id"] == "f0010"


def test_control_non_numeric_and_uppercase_ids_ignored(tmp_path):
    store = _store(tmp_path, "nonnumeric.json", [
        {"id": "f", "status": "pending"},
        {"id": "fabc", "status": "pending"},
        {"id": "F0009", "status": "pending"},
        {"id": None, "status": "pending"},
        {"id": 123, "status": "pending"},
    ])
    assert store.add("hello", "Hi", rating=1)["id"] == "f0001"


def test_control_duplicate_detection_still_rejects(tmp_path):
    store = _store(tmp_path, "duplicate.json", [
        {"id": HUGE, "status": "pending"},
        {"id": "f0002", "user": "u", "assistant": "a", "corrected": "",
         "rating": 1, "status": "pending"},
    ])
    with pytest.raises(FeedbackError, match="feedback is already queued"):
        store.add("u", "a", rating=1)


def test_control_whitespace_and_sign_prefixed_ids_ignored(tmp_path):
    store = _store(tmp_path, "signs.json", [
        {"id": "f+1", "status": "pending"},
        {"id": "f-1", "status": "pending"},
        {"id": "f 0001", "status": "pending"},
    ])
    assert store.add("hello", "Hi", rating=1)["id"] == "f0001"
