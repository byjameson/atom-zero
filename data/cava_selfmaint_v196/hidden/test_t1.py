from __future__ import annotations

import pytest

from atomzero.doc_memory import DocMemory
from atomzero.timeline import extract_timeline


def _crowded_docs() -> DocMemory:
    docs = DocMemory(":memory:")
    blocks = [{
        "text": "Filler sentence about a local archive.",
        "page": None,
        "section": "",
    }] * 5001
    assert docs.add_blocks("filler.txt", blocks, title="Filler") == 5001
    assert docs.add_text(
        "target.txt", "The launch happened on 5 January 2020.",
        title="Target") == 1
    return docs


def test_timeline_finds_a_source_after_the_generic_chunk_scan():
    docs = _crowded_docs()
    try:
        result = extract_timeline(docs, source="target.txt")
        assert result["count"] == 1
        event = result["events"][0]
        assert event["date"] == "2020-01-05"
        assert event["precision"] == "day"
        assert event["source"] == "target.txt"
        assert event["title"] == "Target"
    finally:
        docs.close()


def test_control_short_source_timeline_is_unchanged():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("short.txt", "The launch happened on 5 January 2020.",
                      title="Short")
        result = extract_timeline(docs, source="short.txt")
        assert result["count"] == 1
        assert result["events"][0]["source"] == "short.txt"
    finally:
        docs.close()


def test_control_missing_source_still_raises_source_not_found():
    from atomzero.doc_memory import SourceNotFound

    docs = _crowded_docs()
    try:
        with pytest.raises(SourceNotFound):
            extract_timeline(docs, source="missing.txt")
    finally:
        docs.close()


def test_control_unfiltered_timeline_still_returns_early_events():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("short.txt", "The launch happened on 5 January 2020.",
                      title="Short")
        result = extract_timeline(docs)
        assert result["count"] == 1
        assert result["events"][0]["date"] == "2020-01-05"
    finally:
        docs.close()
