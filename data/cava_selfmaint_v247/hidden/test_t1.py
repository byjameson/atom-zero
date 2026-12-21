"""Hidden tests for JEPAReranker.rerank nested hit aliasing."""
from __future__ import annotations

from atomzero.jepa_rerank import JEPAReranker


def _embed(texts):
    return [[1.0, 0.0] for _ in texts]


def test_nested_dict_is_not_shared_with_input_hit():
    hit = {"chunk": "alpha", "meta": {"tag": "original"}}
    result = JEPAReranker(embed=_embed).rerank("q", [hit])
    result[0]["meta"]["tag"] = "changed"
    assert hit["meta"]["tag"] == "original"


def test_nested_list_is_not_shared_with_input_hit():
    hit = {"chunk": "alpha", "tags": ["original"]}
    result = JEPAReranker(embed=_embed).rerank("q", [hit])
    result[0]["tags"].append("changed")
    assert hit["tags"] == ["original"]


def test_deeply_nested_containers_are_independent():
    hit = {"chunk": "alpha", "meta": {"flags": ["a"], "raw": {"n": 1}}}
    result = JEPAReranker(embed=_embed, title_view=True).rerank("q", [hit])
    result[0]["meta"]["flags"].append("b")
    result[0]["meta"]["raw"]["n"] = 2
    assert hit["meta"] == {"flags": ["a"], "raw": {"n": 1}}


def test_control_ordering_and_added_scores_unchanged():
    def embed(texts):
        mapping = {"q": [1.0, 0.0], "a": [1.0, 0.0], "b": [0.0, 1.0]}
        return [mapping.get(text, [0.5, 0.5]) for text in texts]

    hits = [{"chunk": "b", "rerank_score": 1.0},
            {"chunk": "a", "rerank_score": 0.3}]
    out = JEPAReranker(embed=embed, lexical_weight=0.6).rerank("q", hits)
    assert [item["chunk"] for item in out] == ["b", "a"]
    assert out[0]["jepa_score"] == 0.0
    assert out[0]["hybrid_score"] == 0.6
    assert out[0]["rerank_score"] == 1.0
    assert "jepa_score" not in hits[0] and "hybrid_score" not in hits[0]


def test_control_k_and_empty_input_unchanged():
    reranker = JEPAReranker(embed=_embed)
    hits = [{"chunk": "a"}, {"chunk": "b"}]
    assert len(reranker.rerank("q", hits, k=1)) == 1
    assert reranker.rerank("q", []) == []
    assert reranker.score("q", []) == []


def test_control_input_top_level_and_tie_order_unchanged():
    hits = [{"chunk": "first", "source": "a"},
            {"chunk": "second", "source": "b"}]
    out = JEPAReranker(embed=_embed).rerank("q", hits)
    assert [item["chunk"] for item in out] == ["first", "second"]
    assert [item["source"] for item in hits] == ["a", "b"]
    assert all("jepa_score" not in item for item in hits)
