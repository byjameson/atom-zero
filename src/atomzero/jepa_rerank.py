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

    # ``DocMemory`` treats objects with ``.embed`` as dense candidate
    # providers by duck typing. JEPA only reranks candidates; its embeddings
    # must not replace FTS candidates or bypass empty-FTS refusal.
    provides_candidates = False

    def __init__(self, embed, window_embed=None, title_view=False,
                 query_windows=False, lexical_weight=None):
        if not callable(embed):
            raise ValueError("embed must be callable")
        if window_embed is not None and not callable(window_embed):
            raise ValueError("window_embed must be callable")
        if query_windows and window_embed is None:
            raise ValueError("query_windows requires window_embed")
        if lexical_weight is not None:
            if (isinstance(lexical_weight, bool)
                    or not isinstance(lexical_weight, (int, float))
                    or not 0.0 <= float(lexical_weight) <= 1.0):
                raise ValueError("lexical_weight must be in [0, 1]")
        self.embed = embed
        self.window_embed = window_embed
        self.title_view = bool(title_view)
        self.query_windows = bool(query_windows)
        self.lexical_weight = (None if lexical_weight is None
                               else float(lexical_weight))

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
            if self.query_windows:
                raw_query = torch.as_tensor(
                    self.window_embed(str(query)), dtype=torch.float32)
                if raw_query.dim() != 2 or raw_query.shape[0] < 1:
                    raise ValueError(
                        "window_embed must return (windows, dim) for query, "
                        f"got shape {tuple(raw_query.shape)}")
                query_matrix = F.normalize(raw_query, dim=-1)
                expected_width = query_matrix.shape[1]
            else:
                query_vector = self._vectors([query])[0]
                expected_width = query_vector.numel()
            scores = []
            for text in texts:
                windows = torch.as_tensor(
                    self.window_embed(str(text)), dtype=torch.float32)
                if (windows.dim() != 2 or windows.shape[0] < 1
                        or windows.shape[1] != expected_width):
                    raise ValueError(
                        "window_embed must return (windows, dim) matching "
                        f"the query width {expected_width}, got shape "
                        f"{tuple(windows.shape)}")
                windows = F.normalize(windows, dim=-1)
                if self.query_windows:
                    scores.append(
                        float((windows @ query_matrix.T).max()))
                else:
                    scores.append(float((windows @ query_vector).max()))
            return scores
        vectors = self._vectors([query, *texts])
        return (vectors[1:] @ vectors[0]).tolist()

    def rerank(self, query, hits, k=None, key="chunk",
               lexical_weight=None) -> list[dict]:
        """Return hits ordered by JEPA (or lexical-blended) score.

        Ties keep the input order. With ``lexical_weight`` (constructor or
        call override), the final ranking blends each hit's existing
        ``rerank_score`` with the raw JEPA cosine; hits keep their original
        ``rerank_score`` and gain ``jepa_score`` and ``hybrid_score``.
        """
        hits = list(hits)
        if not hits:
            return []
        scores = self.score(query, [hit.get(key, "") for hit in hits])
        if self.title_view:
            titles = [str(hit.get("title", "") or "").replace(
                "_", " ").replace("-", " ") for hit in hits]
            if any(title.strip() for title in titles):
                safe_titles = [title if title.strip() else "untitled"
                               for title in titles]
                title_scores = self.score(query, safe_titles)
                scores = [
                    max(score, title_score) if titles[index].strip()
                    else score
                    for index, (score, title_score) in enumerate(
                        zip(scores, title_scores))]
        if lexical_weight is None:
            weight = self.lexical_weight
        else:
            if (isinstance(lexical_weight, bool)
                    or not isinstance(lexical_weight, (int, float))):
                raise ValueError("lexical_weight must be in [0, 1]")
            try:
                weight = float(lexical_weight)
            except (OverflowError, ValueError, TypeError) as exc:
                raise ValueError(
                    "lexical_weight must be in [0, 1]") from exc
        if weight is not None and not 0.0 <= weight <= 1.0:
            raise ValueError("lexical_weight must be in [0, 1]")
        blended = scores
        if weight is not None:
            blended = [
                weight * float(hit.get("rerank_score") or 0.0)
                + (1.0 - weight) * score
                for hit, score in zip(hits, scores)]
        order = sorted(range(len(hits)), key=lambda index: (
            -blended[index], index))
        if k is not None:
            order = order[:max(0, int(k))]
        from copy import deepcopy

        output = []
        for index in order:
            item = deepcopy(hits[index])
            item["jepa_score"] = float(scores[index])
            if weight is not None:
                item["hybrid_score"] = float(blended[index])
            output.append(item)
        return output
