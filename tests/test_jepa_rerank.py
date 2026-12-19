import pytest
import torch

from atomzero.jepa_rerank import JEPAReranker


def _embed(texts):
    vectors = {
        "launch code": [1.0, 0.0],
        "the launch code is L-7781": [0.9, 0.1],
        "weather tomorrow": [0.0, 1.0],
    }
    return [vectors.get(text, [0.5, 0.5]) for text in texts]


def test_score_returns_cosines_in_input_order():
    reranker = JEPAReranker(embed=_embed)
    scores = reranker.score("launch code", ["weather tomorrow",
                                           "the launch code is L-7781"])
    assert len(scores) == 2
    assert scores[1] > scores[0]
    assert all(-1.0 <= value <= 1.0 for value in scores)


def test_rerank_orders_and_labels_hits():
    reranker = JEPAReranker(embed=_embed)
    hits = [{"chunk": "weather tomorrow", "source": "b"},
            {"chunk": "the launch code is L-7781", "source": "a"}]
    ordered = reranker.rerank("launch code", hits)
    assert [hit["source"] for hit in ordered] == ["a", "b"]
    assert ordered[0]["jepa_score"] > ordered[1]["jepa_score"]
    assert "jepa_score" not in hits[0]


def test_rerank_respects_k_and_empty_input():
    reranker = JEPAReranker(embed=_embed)
    hits = [{"chunk": "weather tomorrow"}, {"chunk": "the launch code is L-7781"}]
    assert len(reranker.rerank("launch code", hits, k=1)) == 1
    assert reranker.rerank("launch code", []) == []
    assert reranker.score("launch code", []) == []


def test_invalid_embed_and_bad_shape_are_rejected():
    with pytest.raises(ValueError):
        JEPAReranker(embed="not callable")
    reranker = JEPAReranker(embed=lambda texts: torch.zeros(3))
    with pytest.raises(ValueError):
        reranker.score("q", ["a", "b"])


def test_window_score_takes_the_best_matching_window():
    def embed(texts):
        return [[1.0, 0.0] for _ in texts]

    def windows(text):
        if text == "target":
            return [[0.0, 1.0], [1.0, 0.0]]
        return [[0.0, 1.0], [0.6, 0.8]]

    reranker = JEPAReranker(embed=embed, window_embed=windows)
    scores = reranker.score("q", ["target", "other"])
    assert scores[0] > scores[1]
    ordered = reranker.rerank(
        "q", [{"chunk": "other"}, {"chunk": "target"}])
    assert ordered[0]["chunk"] == "target"


def test_bad_window_shape_is_rejected():
    reranker = JEPAReranker(
        embed=_embed, window_embed=lambda text: torch.zeros(2))
    with pytest.raises(ValueError):
        reranker.score("q", ["a"])
