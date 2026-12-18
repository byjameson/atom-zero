"""Lightweight lexical tag classifier for Cava Agent's dynamic layer.

This is a deterministic TF-IDF centroid baseline, not a neural classifier. It
lets the agent propose open categories (``release``, ``nebius``, ...) without a
GPU, while the typed core state remains rule-based.

    clf = TagClassifier({"release": ["yayınlama", "release"],
                         "gpu": ["gpu", "ücretli gpu"]}).fit()
    clf.predict_tags("nebius GPU kiralama")  # ["gpu"]
"""
from __future__ import annotations

import math
import re
from collections import Counter

from atomzero.morphology import turkish_lower

WORD = re.compile(r"[a-z0-9çğıöşü_]+")


def _features(text: str) -> list[str]:
    # Prefix stems are a cheap Turkish suffix normaliser for this baseline.
    return [word[:5] for word in WORD.findall(turkish_lower(text))
            if len(word) >= 2]


class TagClassifier:
    def __init__(self, examples: dict[str, list[str]], *,
                 threshold: float = 0.25):
        from copy import deepcopy

        self.examples = deepcopy(examples)
        self.threshold = threshold
        self.idf: dict[str, float] = {}
        self.centroids: dict[str, dict[str, float]] = {}

    def fit(self) -> "TagClassifier":
        docs = [(tag, _features(text))
                for tag, texts in self.examples.items()
                for text in texts]
        df: Counter[str] = Counter()
        for _, feats in docs:
            df.update(set(feats))
        total = max(len(docs), 1)
        self.idf = {term: math.log((1 + total) / (1 + count)) + 1
                    for term, count in df.items()}
        sums: dict[str, Counter[str]] = {}
        counts: Counter[str] = Counter()
        for tag, feats in docs:
            counts[tag] += 1
            bucket = sums.setdefault(tag, Counter())
            for term, count in Counter(feats).items():
                bucket[term] += count * self.idf.get(term, 1.0)
        self.centroids = {}
        for tag, bucket in sums.items():
            norm = math.sqrt(sum(value * value for value in bucket.values()))
            if norm:
                self.centroids[tag] = {
                    term: value / norm for term, value in bucket.items()}
        return self

    def scores(self, text: str) -> dict[str, float]:
        if not self.centroids:
            raise ValueError("fit() first")
        feats = Counter(_features(text))
        vector = {term: count * self.idf.get(term, 0.0)
                  for term, count in feats.items()}
        norm = math.sqrt(sum(value * value for value in vector.values()))
        if not norm:
            return {}
        return {tag: sum(vector.get(term, 0.0) * weight
                        for term, weight in centroid.items()) / norm
                for tag, centroid in self.centroids.items()}

    def predict_tags(self, text: str, max_tags: int = 3) -> list[str]:
        scores = [(tag, score) for tag, score in self.scores(text).items()
                  if score >= self.threshold]
        scores.sort(key=lambda item: item[1], reverse=True)
        return [tag for tag, _ in scores[:max(0, max_tags)]]
