"""Hidden audit85 tests: relations.extract_relations non-finite limit overflow.

Target region: atomzero/relations.py::extract_relations (lines 123:126).
`int(limit)` only catches `(TypeError, ValueError)`; float('inf') and Decimal
Infinity raise OverflowError instead of using the existing fallback limit=100.
Base tests below fail with OverflowError; controls pass on both mirrors.
"""
from __future__ import annotations

import json
from decimal import Decimal

from atomzero.relations import extract_relations


def _docs(tmp_path):
    """Build a tiny persisted document corpus with explicit relation lines."""
    from atomzero.doc_memory import DocMemory
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text(
        "geo.txt",
        "Ankara is the capital of Turkey. Ankara is in Turkey. "
        "Istanbul is in Turkey. Ankara is the capital of Turkey.",
        title="Geography",
    )
    docs.add_text(
        "bio.txt",
        "Marie Curie is a physicist. Marie Curie is in Poland. "
        "Pierre Curie is a physicist.",
        title="Biography",
    )
    return docs


def test_inf_limit_falls_back_to_default_behavior(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    actual = extract_relations(docs, limit=float("inf"))
    assert actual == expected


def test_negative_inf_limit_falls_back_to_default_behavior(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    actual = extract_relations(docs, limit=float("-inf"))
    assert actual == expected


def test_decimal_infinity_limit_falls_back_to_default(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    actual = extract_relations(docs, limit=Decimal("Infinity"))
    assert actual == expected


def test_decimal_negative_infinity_limit_falls_back_to_default(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    actual = extract_relations(docs, limit=Decimal("-Infinity"))
    assert actual == expected


def test_inf_limit_with_filter_matches_default(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, entity="Ankara", limit=100)
    actual = extract_relations(docs, entity="Ankara", limit=float("inf"))
    assert actual == expected
    assert actual["relations"]


def test_nan_limit_falls_back_to_default(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    assert extract_relations(docs, limit=float("nan")) == expected


def test_bad_string_limit_falls_back_to_default(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    assert extract_relations(docs, limit="bad") == expected


def test_none_limit_falls_back_to_default(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=100)
    assert extract_relations(docs, limit=None) == expected


def test_valid_finite_limit_is_respected(tmp_path):
    docs = _docs(tmp_path)
    result = extract_relations(docs, limit=1)
    assert len(result["relations"]) <= 1


def test_huge_finite_integer_still_clamps_without_error(tmp_path):
    docs = _docs(tmp_path)
    expected = extract_relations(docs, limit=5000)
    assert extract_relations(docs, limit=10**30) == expected


def test_source_filter_still_works(tmp_path):
    docs = _docs(tmp_path)
    result = extract_relations(docs, source="geo.txt", limit=float("inf"))
    assert result["relations"]
    assert all(item["source"] == "geo.txt" for item in result["relations"])


def test_relation_filter_still_works(tmp_path):
    docs = _docs(tmp_path)
    result = extract_relations(docs, relation="capital_of", limit=float("inf"))
    assert result["relations"]
    assert all(item["relation"] == "capital_of" for item in result["relations"])
