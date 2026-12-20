"""Hidden tests for research_queue._clean_pages integer-only validation."""
from __future__ import annotations

import pytest

from atomzero.research_queue import (
    ResearchQueue, ResearchQueueError, _clean_pages)


@pytest.mark.parametrize("bad", [True, 1.9, 2.0, "2", " 3 ", 5.0])
def test_clean_pages_rejects_non_integer_values(bad):
    with pytest.raises(ResearchQueueError):
        _clean_pages(bad)


@pytest.mark.parametrize("bad", [True, 1.9, "2"])
def test_queue_add_rejects_coerced_pages_without_writing(tmp_path, bad):
    queue = ResearchQueue(tmp_path / "v217_queue_bad.json")
    with pytest.raises(ResearchQueueError):
        queue.add("Ankara", pages=bad)
    assert queue.list() == []


def test_control_valid_integer_pages_unchanged(tmp_path):
    for pages in (1, 2, 5):
        assert _clean_pages(pages) == pages
    queue = ResearchQueue(tmp_path / "v217_queue_valid.json")
    item = queue.add("Ankara", lang="en", pages=3)
    assert item["max_pages"] == 3
    assert item["status"] == "pending"
    assert len(queue.list()) == 1


def test_control_invalid_pages_still_rejected():
    for bad in (0, 6, -1, "abc", None, [], False, float("nan")):
        with pytest.raises(ResearchQueueError):
            _clean_pages(bad)
