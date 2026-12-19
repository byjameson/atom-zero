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


def test_title_view_promotes_a_matching_title():
    def embed(texts):
        mapping = {
            "q": [1.0, 0.0],
            "chunk a": [0.9, 0.1],
            "chunk b": [0.0, 1.0],
            "doc a": [0.0, 1.0],
            "doc b": [1.0, 0.0],
        }
        return [mapping.get(text, [0.5, 0.5]) for text in texts]

    hits = [{"chunk": "chunk a", "title": "doc_a"},
            {"chunk": "chunk b", "title": "doc_b"}]
    plain = JEPAReranker(embed=embed).rerank("q", hits)
    titled = JEPAReranker(embed=embed, title_view=True).rerank("q", hits)
    assert plain[0]["chunk"] == "chunk a"
    assert titled[0]["chunk"] == "chunk b"
    assert titled[0]["jepa_score"] == pytest.approx(1.0)


def test_query_windows_takes_best_query_document_window_pair():
    def windows(text):
        mapping = {
            "q": [[1.0, 0.0], [0.0, 1.0]],
            "doc a": [[0.0, 1.0]],
        }
        return mapping[text]

    mean_reranker = JEPAReranker(embed=_embed, window_embed=windows)
    query_reranker = JEPAReranker(
        embed=_embed, window_embed=windows, query_windows=True)
    assert mean_reranker.score("q", ["doc a"])[0] == pytest.approx(0.7071,
                                                                    abs=1e-3)
    assert query_reranker.score("q", ["doc a"])[0] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        JEPAReranker(embed=_embed, query_windows=True)


def test_lexical_weight_blends_rerank_score_and_flips_order():
    def embed(texts):
        mapping = {"q": [1.0, 0.0], "a": [1.0, 0.0], "b": [0.2, 0.98]}
        return [mapping.get(text, [0.5, 0.5]) for text in texts]

    hits = [{"chunk": "a", "rerank_score": 0.3},
            {"chunk": "b", "rerank_score": 1.0}]
    pure = JEPAReranker(embed=embed).rerank("q", hits)
    assert pure[0]["chunk"] == "a"
    assert "hybrid_score" not in pure[0]
    blended = JEPAReranker(
        embed=embed, lexical_weight=0.6).rerank("q", hits)
    assert blended[0]["chunk"] == "b"
    assert blended[0]["hybrid_score"] == pytest.approx(0.6 * 1.0 + 0.4 * 0.2)
    assert blended[0]["rerank_score"] == 1.0
    with pytest.raises(ValueError):
        JEPAReranker(embed=embed, lexical_weight=1.5)
    with pytest.raises(ValueError):
        JEPAReranker(embed=embed).rerank(
            "q", hits, lexical_weight=-0.1)
