"""Hidden tests for knowledge_gaps._clean_query non-string validation."""
from __future__ import annotations

import pytest

from atomzero.knowledge_gaps import (
    KnowledgeGapError, KnowledgeGapStore, _clean_query)


@pytest.mark.parametrize(
    "bad", [123, 3.5, True, ["what is x"], {"query": "x"}, ("what", "x")])
def test_add_rejects_non_string_query(tmp_path, bad):
    store = KnowledgeGapStore(tmp_path / "v211_gaps.json")
    with pytest.raises(KnowledgeGapError):
        store.add(bad)
    assert store.list() == []


@pytest.mark.parametrize("bad", [123, True, ["what is x"], {"query": "x"}])
def test_clean_query_rejects_non_string_values(bad):
    with pytest.raises(KnowledgeGapError):
        _clean_query(bad)


def test_control_clean_query_normalizes_valid_strings():
    assert _clean_query("  What   is\tX?  ") == "What is X?"
    assert _clean_query("hello\nworld") == "hello world"


def test_control_valid_add_dedupes_normalized_queries(tmp_path):
    store = KnowledgeGapStore(tmp_path / "v211_gaps_valid.json")
    first = store.add("  What is   the launch code? ", session_id="s1")
    second = store.add("what is the launch code?", session_id="s2")
    assert first["id"] == second["id"]
    assert second["count"] == 2
    assert store.list()[0]["query"] == "What is the launch code?"


def test_control_empty_and_missing_queries_rejected(tmp_path):
    store = KnowledgeGapStore(tmp_path / "v211_gaps_empty.json")
    for bad in ("", "   ", None):
        with pytest.raises(KnowledgeGapError):
            store.add(bad)


def test_control_length_and_nul_validation_unchanged():
    with pytest.raises(KnowledgeGapError):
        _clean_query("x" * 501)
    with pytest.raises(KnowledgeGapError):
        _clean_query("bad\x00query")
