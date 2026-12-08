"""Calibrated router wrapper: threshold, margin and abstention logic."""
from __future__ import annotations

import numpy as np

from research.calibrated_router import CalibratedRouter


class FakeModel:
    classes_ = np.array(["abstain", "code", "document", "math"])

    def __init__(self, proba):
        self.proba = np.array(proba, dtype=float)

    def predict_proba(self, texts):
        return np.array([self.proba])


def test_confident_domain_is_routed() -> None:
    router = CalibratedRouter(
        FakeModel([0.02, 0.90, 0.05, 0.03]), threshold=0.6, margin=0.1)
    assert router.predict("fix the python file")["expert"] == "code"


def test_low_confidence_abstains() -> None:
    router = CalibratedRouter(
        FakeModel([0.05, 0.40, 0.35, 0.20]), threshold=0.6, margin=0.1)
    assert router.predict("something")["expert"] == "abstain"


def test_small_margin_abstains_even_when_top_is_high() -> None:
    router = CalibratedRouter(
        FakeModel([0.01, 0.51, 0.48, 0.00]), threshold=0.4, margin=0.1)
    assert router.predict("ambiguous")["expert"] == "abstain"


def test_top_abstain_class_always_abstains() -> None:
    router = CalibratedRouter(
        FakeModel([0.90, 0.05, 0.03, 0.02]), threshold=0.1, margin=0.0)
    assert router.predict("hello")["expert"] == "abstain"
