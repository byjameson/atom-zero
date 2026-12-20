"""Product wiring: DocMemory.search can use a hybrid JEPA reranker."""
import numpy as np
import pytest

from atomzero.doc_memory import DocMemory
from atomzero.jepa_rerank import JEPAReranker


def _embed(texts):
    vectors = []
    for text in texts:
        low = str(text).lower()
        if text == "launch code" or "w-7781" in low:
            vectors.append([1.0, 0.0])
        else:
            vectors.append([0.0, 1.0])
    return np.asarray(vectors, dtype=np.float32)


def test_doc_memory_search_populates_lexical_scores_for_jepa_hybrid(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    try:
        docs.add_text("a.txt", "The launch code is L-7781.")
        docs.add_text("b.txt", "The launch code is W-7781.")
        docs.reranker = JEPAReranker(
            embed=_embed, title_view=True, lexical_weight=0.5)
        results = docs.search("launch code", k=2)
    finally:
        docs.close()
    assert results
    for hit in results:
        assert "rerank_score" in hit
        assert "hybrid_score" in hit
        assert "jepa_score" in hit
        assert hit["hybrid_score"] == pytest.approx(
            0.5 * float(hit["rerank_score"]) + 0.5 * hit["jepa_score"])
    assert results[0]["source"] == "b.txt"


def test_jepa_reranker_does_not_enable_dense_candidates_or_bypass_refusal(
        tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    try:
        docs.add_text("a.txt", "The launch code is L-7781. Unrelated prose.")
        reranker = JEPAReranker(
            embed=lambda texts: np.ones((len(texts), 2), dtype=np.float32))
        docs.reranker = reranker
        assert docs._vector_model_key(reranker) == docs._vector_model_key(
            None)
        assert docs.search("zzzz absent query xyzzy", k=3) == []
        hits = docs.search("launch code", k=2)
        assert hits and hits[0]["source"] == "a.txt"
        assert "jepa_score" in hits[0]
    finally:
        docs.close()
