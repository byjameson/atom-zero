"""Hidden audit66 tests: NeuralReranker.rerank negative k slice behavior.

Target: atomzero/neural_embedder.py::NeuralReranker.rerank(). Negative k is
used directly as a slice bound, returning suffix-dropped hits instead of []
for a non-positive limit. Non-positive k must yield []; positive/default k
ordering, precomputed neural_score handling and input immutability stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import torch

from atomzero.neural_embedder import NeuralReranker


def _encoder(texts):
    rows = []
    for text in texts:
        low = text.lower()
        if "alpha" in low:
            rows.append([1.0, 0.0])
        elif "beta" in low:
            rows.append([0.0, 1.0])
        else:
            rows.append([0.0, 0.0])
    return torch.tensor(rows, dtype=torch.float32)


HITS = [
    {"chunk": "alpha one", "source": "a"},
    {"chunk": "beta two", "source": "b"},
    {"chunk": "alpha three", "source": "c"},
]


def _reranker():
    return NeuralReranker(encoder=_encoder)


# ---------------------------------------------------------------- defects

def test_defect_negative_one_k_returns_empty():
    assert _reranker().rerank("alpha", HITS, k=-1) == []


def test_defect_negative_two_k_returns_empty():
    assert _reranker().rerank("alpha", HITS, k=-2) == []


def test_defect_large_negative_k_returns_empty():
    assert _reranker().rerank("alpha", HITS, k=-5) == []


def test_defect_negative_k_two_hits_returns_empty():
    assert _reranker().rerank("alpha", HITS[:2], k=-1) == []


def test_defect_negative_k_with_precomputed_scores_returns_empty():
    hits = [
        {"chunk": "one", "neural_score": 0.9},
        {"chunk": "two", "neural_score": 0.4},
        {"chunk": "three", "neural_score": 0.1},
    ]
    assert _reranker().rerank("query", hits, k=-1) == []


def test_defect_negative_k_single_hit_returns_empty():
    assert _reranker().rerank("alpha", HITS[:1], k=-1) == []


# ---------------------------------------------------------------- controls

def test_control_zero_k_returns_empty():
    assert _reranker().rerank("alpha", HITS, k=0) == []


def test_control_k_one_returns_best_hit():
    ranked = _reranker().rerank("alpha", HITS, k=1)
    assert len(ranked) == 1
    assert ranked[0]["source"] == "a"
    assert ranked[0]["neural_score"] == 1.0


def test_control_k_two_returns_top_two_descending():
    ranked = _reranker().rerank("alpha", HITS, k=2)
    assert [hit["source"] for hit in ranked] == ["a", "c"]
    assert ranked[0]["neural_score"] == 1.0
    assert ranked[1]["neural_score"] == 1.0


def test_control_default_k_and_tie_order_preserved():
    ranked = _reranker().rerank("alpha", HITS)
    assert [hit["source"] for hit in ranked] == ["a", "c", "b"]
    assert all("neural_score" in hit for hit in ranked)


def test_control_empty_hits_returns_empty():
    assert _reranker().rerank("alpha", [], k=-1) == []
    assert _reranker().rerank("alpha", [], k=3) == []


def test_control_precomputed_scores_positive_k_unchanged():
    hits = [
        {"chunk": "one", "neural_score": 0.2},
        {"chunk": "two", "neural_score": 0.9},
        {"chunk": "three", "neural_score": 0.5},
    ]
    ranked = _reranker().rerank("query", hits, k=2)
    assert [hit["chunk"] for hit in ranked] == ["two", "three"]
    assert not any("neural_score" not in hit for hit in ranked)


def test_control_does_not_mutate_input_hits():
    hits = [dict(hit) for hit in HITS]
    snapshot = [dict(hit) for hit in hits]
    _reranker().rerank("alpha", hits, k=2)
    assert hits == snapshot
