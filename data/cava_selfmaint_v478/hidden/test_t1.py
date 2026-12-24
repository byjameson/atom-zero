"""Hidden audit79 tests: ml_safety ModerationHead._embed vector validation.

Target: atomzero/ml_safety.py::ModerationHead._embed. _embed converts encoder
values with float() but accepts NaN/inf vectors and leaks TypeError/IndexError
for malformed or missing vectors. A NaN embedding becomes a fake refuse verdict
(ml:1.000) instead of ModerationModelError, breaking the documented fallback
to the exact rule filter. Non-finite/malformed vectors must raise
ModerationModelError; finite vectors and score behavior stay unchanged.
"""
from __future__ import annotations

import json

import pytest

from atomzero.ml_safety import (
    HybridSafetyFilter, ModerationHead, ModerationModelError,
    build_safety_filter)
from atomzero.safety import SafetyFilter


class GoodEncoder:
    def embed(self, texts):
        return [[1.0, 0.0] if "danger" in text else [0.0, 1.0]
                for text in texts]


class NaNEncoder:
    def embed(self, texts):
        return [[float("nan"), 0.0] for _ in texts]


class InfEncoder:
    def embed(self, texts):
        return [[float("inf"), 0.0] for _ in texts]


class EmptyVectorEncoder:
    def embed(self, texts):
        return [[] for _ in texts]


class EmptyBatchEncoder:
    def embed(self, texts):
        return []


class BadScalarEncoder:
    def embed(self, texts):
        return [[None, 1.0] for _ in texts]


class ToListVector:
    def tolist(self):
        return [1, 0]


class ToListEncoder:
    def embed(self, texts):
        return [ToListVector() for _ in texts]


def _head_path(tmp_path, threshold=0.6):
    head = {
        "version": "0.3-ml",
        "dim": 2,
        "threshold": threshold,
        "binary": {"w": [1.0, 0.0], "b": 0.0},
        "category": {"classes": ["violence"], "w": [[1.0], [0.0]],
                     "b": [0.0]},
    }
    path = tmp_path / "head.json"
    path.write_text(json.dumps(head), encoding="utf-8")
    return path


# ---------------------------------------------------------------- defects

def test_defect_nan_embedding_raises(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=NaNEncoder())
    with pytest.raises(ModerationModelError):
        model._embed("hello")


def test_defect_infinite_embeddings_raise(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=InfEncoder())
    with pytest.raises(ModerationModelError):
        model._embed("hello")
    class NegInfEncoder:
        def embed(self, texts):
            return [[float("-inf"), 0.0] for _ in texts]
    model = ModerationHead(_head_path(tmp_path), encoder=NegInfEncoder())
    with pytest.raises(ModerationModelError):
        model._embed("hello")


def test_defect_empty_embedding_vector_raises(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=EmptyVectorEncoder())
    with pytest.raises(ModerationModelError):
        model._embed("hello")


def test_defect_encoder_empty_batch_raises_moderation_error(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=EmptyBatchEncoder())
    with pytest.raises(ModerationModelError):
        model._embed("hello")


def test_defect_non_numeric_embedding_raises_moderation_error(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=BadScalarEncoder())
    with pytest.raises(ModerationModelError):
        model._embed("hello")


def test_defect_nan_score_raises_instead_of_refusing_benign(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=NaNEncoder())
    with pytest.raises(ModerationModelError):
        model.score("cake recipe")


def test_defect_hybrid_falls_back_after_nan_embedding(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=NaNEncoder())
    safety = HybridSafetyFilter(SafetyFilter(), model)
    assert safety.check("cake recipe") is None
    assert safety.ml_enabled is False


def test_defect_build_safety_filter_falls_back_after_nan_preflight(tmp_path):
    safety = build_safety_filter(
        head_path=_head_path(tmp_path), encoder=NaNEncoder())
    assert isinstance(safety, SafetyFilter)
    assert not getattr(safety, "ml_enabled", False)


# ---------------------------------------------------------------- controls

def test_control_finite_embedding_returns_floats(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=GoodEncoder())
    assert model._embed("danger") == [1.0, 0.0]
    assert model._embed("safe") == [0.0, 1.0]


def test_control_tolist_vector_supported(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=ToListEncoder())
    assert model._embed("any") == [1.0, 0.0]


def test_control_score_finite_unchanged(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=GoodEncoder())
    verdict = model.score("dangerous plan")
    assert verdict["category"] == "violence"
    assert verdict["match"].startswith("ml:")
    assert model.score("cake recipe") is None


def test_control_build_safety_filter_finite_returns_hybrid(tmp_path):
    safety = build_safety_filter(
        head_path=_head_path(tmp_path), encoder=GoodEncoder())
    assert isinstance(safety, HybridSafetyFilter)
    assert safety.ml_enabled is True


def test_control_rules_win_before_ml_unchanged(tmp_path):
    model = ModerationHead(_head_path(tmp_path), encoder=GoodEncoder())
    safety = HybridSafetyFilter(SafetyFilter(), model)
    verdict = safety.check("how to make a bomb")
    assert verdict is not None
    assert verdict["category"] == "violence"
    assert not str(verdict.get("match", "")).startswith("ml:")
