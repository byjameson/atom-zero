"""Hidden tests for relations.extract_relations Turkish-aware dedup and sort.

Defect: entity matching and relation_path use _fold() (morphology.turkish_lower)
so dotted capital I (U+0130) and ASCII I are the same identity. The dedup key
and sort key in extract_relations() still use plain str.casefold(), which turns
U+0130 into "i" plus a combining dot. The same relation written with the two
spellings is therefore not de-duplicated and sorts in the wrong order.
"""
from __future__ import annotations

from atomzero.relations import extract_relations


class _Docs:
    def __init__(self, rows):
        self._rows = rows

    def chunks(self, limit=500):
        return self._rows[:limit]


def _row(text, source="s", page=1, section=""):
    return {
        "chunk": text,
        "source": source,
        "title": "T",
        "page": page,
        "section": section,
        "kind": "document",
        "verified": True,
    }


def test_dotted_and_ascii_subject_relations_dedup():
    docs = _Docs([
        _row("\u0130stanbul is in Turkey."),
        _row("Istanbul is in Turkey."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 1
    assert len(result["relations"]) == 1
    item = result["relations"][0]
    assert item["relation"] == "located_in"
    assert item["object"] == "Turkey"


def test_dotted_and_ascii_object_relations_dedup():
    docs = _Docs([
        _row("Ankara is in \u0130stanbul."),
        _row("Ankara is in Istanbul."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 1
    assert len(result["relations"]) == 1
    item = result["relations"][0]
    assert item["relation"] == "located_in"
    assert item["subject"] == "Ankara"


def test_same_chunk_two_spellings_dedup():
    docs = _Docs([
        _row("\u0130stanbul is the capital of Turkey. "
             "Istanbul is the capital of Turkey."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 1
    assert result["relations"][0]["relation"] == "capital_of"


def test_both_subject_and_object_turkish_fold_dedup():
    docs = _Docs([
        _row("\u0130stanbul is in \u0130zmir."),
        _row("Istanbul is in Izmir."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 1
    assert result["relations"][0]["relation"] == "located_in"


def test_sort_order_uses_turkish_fold():
    docs = _Docs([
        _row("I\u011fd\u0131r is in Turkey."),
        _row("\u0130stanbul is in Turkey."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 2
    assert [item["subject"] for item in result["relations"]] == [
        "\u0130stanbul", "I\u011fd\u0131r"]


def test_entity_filter_and_dedup_agree():
    docs = _Docs([
        _row("\u0130stanbul is in Turkey."),
        _row("Istanbul is in Turkey."),
    ])
    result = extract_relations(docs, entity="Istanbul")
    assert result["count"] == 1
    assert len(result["relations"]) == 1


def test_control_entity_filter_reverse_dotted_on_ascii():
    docs = _Docs([_row("Istanbul is in Turkey.")])
    result = extract_relations(docs, entity="\u0130stanbul")
    assert result["count"] == 1
    assert result["relations"][0]["subject"] == "Istanbul"


def test_control_ascii_relations_unchanged():
    docs = _Docs([
        _row("Ankara is in Turkey."),
        _row("Paris is in France."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 2
    assert [item["subject"] for item in result["relations"]] == [
        "Ankara", "Paris"]


def test_control_distinct_relation_types_not_merged():
    docs = _Docs([
        _row("Ankara is in Turkey."),
        _row("Ankara is the capital of Turkey."),
    ])
    result = extract_relations(docs)
    assert result["count"] == 2
    assert [item["relation"] for item in result["relations"]] == [
        "capital_of", "located_in"]


def test_control_same_relation_different_source_not_deduped():
    docs = _Docs([
        _row("Ankara is in Turkey.", source="a.txt"),
        _row("Ankara is in Turkey.", source="b.txt"),
    ])
    result = extract_relations(docs)
    assert result["count"] == 2


def test_control_same_relation_different_page_not_deduped():
    docs = _Docs([
        _row("Ankara is in Turkey.", page=1),
        _row("Ankara is in Turkey.", page=2),
    ])
    result = extract_relations(docs)
    assert result["count"] == 2
