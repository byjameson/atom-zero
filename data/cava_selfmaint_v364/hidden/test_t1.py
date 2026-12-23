"""Hidden tests for JEPAReranker.rerank lexical_weight override validation.

Defect: the per-call ``lexical_weight`` override is converted with ``float()``
without the constructor's type validation.  It accepts booleans and numeric
strings and leaks ``OverflowError`` for huge Python ints instead of raising the
documented ``ValueError("lexical_weight must be in [0, 1]")``.
"""
from __future__ import annotations

import pytest

from atomzero.jepa_rerank import JEPAReranker


def _embed(texts):
    mapping = {"q": [1.0, 0.0], "a": [1.0, 0.0], "b": [0.0, 1.0]}
    return [mapping.get(text, [0.5, 0.5]) for text in texts]


HITS = [
    {"chunk": "a", "rerank_score": 0.3},
    {"chunk": "b", "rerank_score": 1.0},
]


@pytest.mark.parametrize("value", [True, False])
def test_override_rejects_bool_weights(value):
    with pytest.raises(ValueError, match="lexical_weight must be in \\[0, 1\\]"):
        JEPAReranker(embed=_embed).rerank(
            "q", HITS, lexical_weight=value)


@pytest.mark.parametrize("value", ["0.5", "0", "1"])
def test_override_rejects_numeric_strings(value):
    with pytest.raises(ValueError, match="lexical_weight must be in \\[0, 1\\]"):
        JEPAReranker(embed=_embed).rerank(
            "q", HITS, lexical_weight=value)


@pytest.mark.parametrize("value", [[], {}])
def test_override_rejects_non_numeric_shapes(value):
    with pytest.raises(ValueError, match="lexical_weight must be in \\[0, 1\\]"):
        JEPAReranker(embed=_embed).rerank(
            "q", HITS, lexical_weight=value)


@pytest.mark.parametrize("value", [10**400, -(10**400)])
def test_override_huge_int_raises_value_error(value):
    with pytest.raises(ValueError, match="lexical_weight must be in \\[0, 1\\]"):
        JEPAReranker(embed=_embed).rerank(
            "q", HITS, lexical_weight=value)


@pytest.mark.parametrize("value", [
    float("nan"), float("inf"), -0.1, 1.1,
])
def test_control_out_of_range_and_non_finite_still_value_error(value):
    with pytest.raises(ValueError, match="lexical_weight must be in \\[0, 1\\]"):
        JEPAReranker(embed=_embed).rerank(
            "q", HITS, lexical_weight=value)


def test_control_valid_override_weights_unchanged():
    reranker = JEPAReranker(embed=_embed)
    pure = reranker.rerank("q", HITS, lexical_weight=0)
    assert [item["chunk"] for item in pure] == ["a", "b"]
    assert pure[0]["hybrid_score"] == pytest.approx(1.0)
    assert pure[1]["hybrid_score"] == pytest.approx(0.0)

    lex = reranker.rerank("q", HITS, lexical_weight=1)
    assert [item["chunk"] for item in lex] == ["b", "a"]
    assert lex[0]["hybrid_score"] == pytest.approx(1.0)
    assert lex[1]["hybrid_score"] == pytest.approx(0.3)

    blended = reranker.rerank("q", HITS, lexical_weight=0.5)
    assert [item["chunk"] for item in blended] == ["a", "b"]
    assert blended[0]["hybrid_score"] == pytest.approx(0.65)
    assert blended[1]["hybrid_score"] == pytest.approx(0.5)
    assert all("hybrid_score" not in hit for hit in HITS)


def test_control_none_override_and_constructor_unchanged():
    reranker = JEPAReranker(embed=_embed, lexical_weight=0.6)
    out = reranker.rerank("q", HITS, lexical_weight=None)
    assert [item["chunk"] for item in out] == ["b", "a"]
    assert out[0]["hybrid_score"] == pytest.approx(0.6)
    assert out[1]["hybrid_score"] == pytest.approx(0.58)

    with pytest.raises(ValueError):
        JEPAReranker(embed=_embed, lexical_weight=True)
    with pytest.raises(ValueError):
        JEPAReranker(embed=_embed, lexical_weight="0.5")
    assert JEPAReranker(embed=_embed, lexical_weight=0.25).lexical_weight == 0.25
