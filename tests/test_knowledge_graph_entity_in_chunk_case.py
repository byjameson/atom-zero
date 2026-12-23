"""Hidden tests for knowledge_graph._entity_in_chunk case handling.

Defect: _entity_in_chunk(needle, chunk) lowercased chunk before the regex but
inserted re.escape(needle) verbatim. A caller passing an uppercase or
mixed-case entity such as "AI" or "Ankara" therefore failed to match even an
identical occurrence in the chunk, while a lowercase needle matched both
cases. The helper is documented as a whole-word match and the chunk is
lowercased to make matching case-insensitive.
"""
from __future__ import annotations

from atomzero.knowledge_graph import _entity_in_chunk, entity_sources


class _StubDocs:
    def __init__(self, chunks):
        self._chunks = chunks

    def chunks(self, limit=500):
        return self._chunks[:limit]


def test_uppercase_needle_matches_identical_uppercase_word():
    assert _entity_in_chunk("AI", "AI works") is True


def test_uppercase_needle_matches_lowercase_word():
    assert _entity_in_chunk("AI", "ai works") is True


def test_mixed_case_needle_matches_any_case_word():
    assert _entity_in_chunk("Ankara", "ANKARA is in Turkey.") is True
    assert _entity_in_chunk("Ankara", "ankara is in Turkey.") is True


def test_uppercase_code_needle_matches_lowercase_code():
    assert _entity_in_chunk("L-7781", "code l-7781 used") is True


def test_multiword_needle_is_case_insensitive():
    assert _entity_in_chunk("Atom Zero", "ATOM ZERO notes") is True


def test_whole_word_boundary_still_rejects_substrings():
    assert _entity_in_chunk("AI", "said") is False
    assert _entity_in_chunk("AI", "main idea") is False
    assert _entity_in_chunk("Ankara", "Ankaras") is False


def test_empty_needle_is_false():
    assert _entity_in_chunk("", "AI works") is False


def test_public_entity_sources_still_matches_uppercase_entity():
    docs = _StubDocs([{"chunk": "Ankara is in Turkey.", "source": "geo"}])
    result = entity_sources(docs, "Ankara")
    assert result["matched_chunks"] == 1
    assert result["sources"][0]["source"] == "geo"
