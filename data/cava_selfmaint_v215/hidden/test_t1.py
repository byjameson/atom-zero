"""Hidden tests for FeedbackStore.add non-integer rating validation."""
from __future__ import annotations

import pytest

from atomzero.feedback import FeedbackError, FeedbackStore


@pytest.mark.parametrize(
    "bad", [True, False, 0.9, 1.9, -1.5, "1", "-1", "0"])
def test_add_rejects_non_integer_ratings(tmp_path, bad):
    store = FeedbackStore(tmp_path / "v214_feedback.json")
    with pytest.raises(FeedbackError):
        store.add("question", "answer", rating=bad)
    assert store.list() == []
    assert not store.path.exists()


@pytest.mark.parametrize("good", [-1, 0, 1])
def test_control_valid_integer_ratings_are_stored(tmp_path, good):
    store = FeedbackStore(tmp_path / f"v214_valid_{good}.json")
    item = store.add("question", "answer", rating=good)
    assert item["rating"] == good
    assert type(item["rating"]) is int
    assert store.list()[0]["rating"] == good


def test_control_duplicate_detection_unchanged(tmp_path):
    store = FeedbackStore(tmp_path / "v214_duplicate.json")
    store.add("hello", "hi", rating=1)
    with pytest.raises(FeedbackError):
        store.add("hello", "hi", rating=1)
    assert len(store.list()) == 1


def test_control_negative_feedback_still_needs_correction(tmp_path):
    store = FeedbackStore(tmp_path / "v214_negative.json")
    item = store.add("question", "wrong", rating=-1)
    with pytest.raises(FeedbackError):
        store.approve(item["id"])
    fixed = store.add("question", "wrong", rating=-1, corrected="right")
    assert store.approve(fixed["id"])["status"] == "approved"


def test_control_out_of_range_and_non_numeric_rejected(tmp_path):
    store = FeedbackStore(tmp_path / "v214_bad_control.json")
    for bad in (2, -2, "abc", None, []):
        with pytest.raises(FeedbackError):
            store.add("question", "answer", rating=bad)
    assert store.list() == []
