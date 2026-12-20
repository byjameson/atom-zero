"""Hidden tests for lexical ConversationMemory.search no-match behavior."""
from __future__ import annotations

from atomzero.conversation_memory import ConversationMemory


def _memory():
    memory = ConversationMemory(":memory:")
    memory.add_record("s", "fact", "warranty",
                      "The warranty period is 24 months.")
    memory.add_record("s", "fact", "shipping",
                      "Delivery takes five local days.")
    return memory


def test_lexical_search_with_no_matching_term_returns_empty():
    memory = _memory()
    try:
        assert memory.search("s", "banana") == []
        assert memory.search("s", "nonexistenttoken") == []
    finally:
        memory.close()


def test_context_does_not_surface_unrelated_record_for_no_match_query():
    memory = _memory()
    try:
        context = memory.context("s", "banana")
        assert "warranty" not in context.lower()
        assert "delivery" not in context.lower()
        assert "RELEVANT" not in context
    finally:
        memory.close()


def test_control_matching_lexical_search_still_returns_only_match():
    memory = _memory()
    try:
        hits = memory.search("s", "warranty")
        assert [hit["value"] for hit in hits] == [
            "The warranty period is 24 months."]
        assert memory.search("s", "") == []
    finally:
        memory.close()


def test_control_fts_operational_error_still_uses_recent_fallback():
    memory = _memory()
    try:
        memory.db.execute("DROP TABLE records_fts")
        memory.db.commit()
        hits = memory.search("s", "warranty")
        assert len(hits) == 2
        assert {hit["key"] for hit in hits} == {"warranty", "shipping"}
    finally:
        memory.close()


def test_control_hybrid_search_and_explicit_filters_still_work():
    memory = _memory()
    try:
        hits = memory.search("s", "warranty", mode="hybrid")
        assert hits and "warranty" in hits[0]["value"]
        assert memory.records("s", "fact", "active")
    finally:
        memory.close()
