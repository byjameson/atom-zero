"""Hidden tests for JEPAReranker constructor lexical_weight validation."""
from __future__ import annotations

import pytest

from atomzero.jepa_rerank import JEPAReranker


def _embed(texts):
    return [[1.0, 0.0] for _ in texts]


@pytest.mark.parametrize("value", [
    True,
    False,
    "0.5",
    "0",
    [],
    {},
])
def test_constructor_rejects_bool_string_and_non_numeric_weights(value):
    with pytest.raises(ValueError):
        JEPAReranker(embed=_embed, lexical_weight=value)


def test_control_none_and_valid_weights_accepted():
    assert JEPAReranker(embed=_embed).lexical_weight is None
    for value, expected in ((0, 0.0), (0.5, 0.5), (1, 1.0), (1.0, 1.0)):
        reranker = JEPAReranker(embed=_embed, lexical_weight=value)
        assert reranker.lexical_weight == expected


def test_control_out_of_range_and_non_finite_weights_rejected():
    for value in (-0.1, 1.1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            JEPAReranker(embed=_embed, lexical_weight=value)


def test_control_other_constructor_validation_and_attributes_unchanged():
    with pytest.raises(ValueError):
        JEPAReranker(embed="not callable")
    with pytest.raises(ValueError):
        JEPAReranker(embed=_embed, window_embed="not callable")
    with pytest.raises(ValueError):
        JEPAReranker(embed=_embed, query_windows=True)
    reranker = JEPAReranker(
        embed=_embed, window_embed=_embed, title_view=True,
        query_windows=True, lexical_weight=0.5)
    assert reranker.embed is _embed
    assert reranker.window_embed is _embed
    assert reranker.title_view is True
    assert reranker.query_windows is True
    assert reranker.lexical_weight == 0.5
    assert reranker.provides_candidates is False
