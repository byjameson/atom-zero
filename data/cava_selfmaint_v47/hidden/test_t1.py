import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.feedback import FeedbackError, FeedbackStore


def _store(tmp_path):
    return FeedbackStore(tmp_path / "feedback.json")


def test_add_save_failure_rolls_back(tmp_path, monkeypatch):
    store = _store(tmp_path)
    before = copy.deepcopy(store.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(store, "_save", boom)
    with pytest.raises(OSError):
        store.add("user text", "assistant text")
    assert store.items == before


def test_add_success_duplicate_and_reload(tmp_path):
    store = _store(tmp_path)
    item = store.add("user text", "assistant text")
    assert item["status"] == "pending"
    reloaded = FeedbackStore(store.path)
    assert [row["id"] for row in reloaded.items] == [item["id"]]
    with pytest.raises(FeedbackError):
        store.add("user text", "assistant text")


def test_add_validation_unchanged(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(FeedbackError):
        store.add("", "assistant text")
    with pytest.raises(FeedbackError):
        store.add("user text", "")
    assert store.items == []
