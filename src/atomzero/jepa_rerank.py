"""Optional JEPA-based reranking for retrieval hits.

The reranker is embedding-agnostic: it takes a callable that turns a list of
texts into one vector per text. A sentence JEPA wrapped with its tokenizer can
provide that callable (see ``research/train_jepa_docs.py`` for the checkpoint),
so ``doc_memory`` can opt into JEPA reranking without depending on it.

    reranker = JEPAReranker(embed=my_jepa_embed)
    hits = reranker.rerank("launch code", hits, k=5)
"""
from __future__ import annotations

import torch
import torch.nn.functional as F

__all__ = ["JEPAReranker"]


class JEPAReranker:
    """Score hits by cosine similarity to the query embedding."""

    def __init__(self, embed, window_embed=None):
        if not callable(embed):
            raise ValueError("embed must be callable")
        if window_embed is not None and not callable(window_embed):
            raise ValueError("window_embed must be callable")
        self.embed = embed
        self.window_embed = window_embed

    def _vectors(self, texts):
        raw = self.embed([str(text) for text in texts])
        vectors = torch.as_tensor(raw, dtype=torch.float32)
        if vectors.dim() != 2 or vectors.shape[0] != len(texts):
            raise ValueError(
                "embed must return one vector per text, got shape "
                f"{tuple(vectors.shape)} for {len(texts)} texts")
        return F.normalize(vectors, dim=-1)

    def score(self, query, texts) -> list[float]:
        """Cosine score of each text against the query, in input order."""
        texts = list(texts)
        if not texts:
            return []
        if self.window_embed is not None:
            query_vector = self._vectors([query])[0]
            scores = []
            for text in texts:
                windows = torch.as_tensor(
                    self.window_embed(str(text)), dtype=torch.float32)
                if (windows.dim() != 2 or windows.shape[0] < 1
                        or windows.shape[1] != query_vector.numel()):
                    raise ValueError(
                        "window_embed must return (windows, dim) matching "
                        f"the query width {query_vector.numel()}, got shape "
                        f"{tuple(windows.shape)}")
                windows = F.normalize(windows, dim=-1)
                scores.append(float((windows @ query_vector).max()))
            return scores
        vectors = self._vectors([query, *texts])
        return (vectors[1:] @ vectors[0]).tolist()

    def rerank(self, query, hits, k=None, key="chunk") -> list[dict]:
        """Return hits ordered by JEPA score (ties keep the input order)."""
        hits = list(hits)
        if not hits:
            return []
        scores = self.score(query, [hit.get(key, "") for hit in hits])
        order = sorted(range(len(hits)), key=lambda index: (-scores[index],
                                                           index))
        if k is not None:
            order = order[:max(0, int(k))]
        output = []
        for index in order:
            item = dict(hits[index])
            item["jepa_score"] = float(scores[index])
            output.append(item)
        return output
