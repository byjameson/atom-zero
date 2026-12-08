"""Inference wrapper for the calibrated router artifact.

The model is a scikit-learn TF-IDF + logistic-regression pipeline trained by
``research/train_calibrated_router.py``. The wrapper applies the calibrated
probability threshold and margin, and abstains when the top class is
``abstain`` or the decision is not confident enough.
"""
from __future__ import annotations

from pathlib import Path

import joblib


class CalibratedRouter:
    def __init__(self, model, *, threshold: float, margin: float):
        self.model = model
        self.threshold = float(threshold)
        self.margin = float(margin)
        self.classes = list(model.classes_)

    @classmethod
    def load(cls, path: str | Path) -> "CalibratedRouter":
        payload = joblib.load(path)
        return cls(payload["model"],
                   threshold=payload["threshold"],
                   margin=payload["margin"])

    def predict(self, text: str) -> dict:
        proba = self.model.predict_proba([text])[0]
        ranked = sorted(zip(self.classes, proba), key=lambda x: -x[1])
        top_label, top = ranked[0]
        second = ranked[1][1] if len(ranked) > 1 else 0.0
        if top_label == "abstain" or top < self.threshold or (
                top - second) < self.margin:
            expert = "abstain"
        else:
            expert = top_label
        return {
            "expert": expert,
            "confidence": round(float(top), 3),
            "scores": {label: round(float(prob), 3)
                       for label, prob in ranked},
        }
