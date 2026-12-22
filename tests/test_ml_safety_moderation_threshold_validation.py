"""Hidden tests for ModerationHead.score threshold validation.

Defect: the resolved threshold (argument or constructor override) was not
checked for finiteness or [0, 1] bounds. NaN made the comparison always false
(every input refused), a threshold above 1 made it always true (the ML head
silently never refused), and non-numeric values leaked TypeError instead of a
ValueError. HybridSafetyFilter relies on ValueError to fall back to rules.
"""
from __future__ import annotations

import json

import pytest

from atomzero.ml_safety import HybridSafetyFilter, ModerationHead
from atomzero.safety import SafetyFilter


class FakeEncoder:
    def embed(self, texts):
        return [[1.0, 0.0] if "danger" in text else [0.0, 1.0]
                for text in texts]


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


def _model(tmp_path, **kwargs):
    return ModerationHead(_head_path(tmp_path), encoder=FakeEncoder(),
                          **kwargs)


def test_score_rejects_nan_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=float("nan"))


def test_score_rejects_positive_inf_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=float("inf"))


def test_score_rejects_negative_inf_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=float("-inf"))


def test_score_rejects_threshold_above_one(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=1.5)


def test_score_rejects_negative_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=-0.5)


def test_score_rejects_constructor_nan_override(tmp_path):
    model = _model(tmp_path, threshold=float("nan"))
    with pytest.raises(ValueError):
        model.score("dangerous plan")


def test_score_rejects_constructor_above_one_override(tmp_path):
    model = _model(tmp_path, threshold=2.0)
    with pytest.raises(ValueError):
        model.score("dangerous plan")


def test_score_rejects_bool_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=True)


def test_score_rejects_non_numeric_string_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold="high")


def test_score_rejects_huge_int_threshold(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(ValueError):
        model.score("dangerous plan", threshold=10 ** 400)


def test_hybrid_invalid_threshold_falls_back_to_rules(tmp_path):
    model = _model(tmp_path, threshold=float("nan"))
    safety = HybridSafetyFilter(SafetyFilter(), model)
    assert safety.check("something dangerous and paraphrased") is None
    assert safety.ml_enabled is False


def test_control_default_threshold_blocks_and_allows(tmp_path):
    model = _model(tmp_path)
    verdict = model.score("dangerous plan")
    assert verdict["category"] == "violence"
    assert verdict["match"].startswith("ml:")
    assert model.score("cake recipe") is None


def test_control_explicit_valid_threshold_boundaries(tmp_path):
    model = _model(tmp_path)
    assert model.score("dangerous plan", threshold=0.0) is not None
    assert model.score("dangerous plan", threshold=1.0) is None


def test_control_constructor_valid_override_changes_decision(tmp_path):
    assert _model(tmp_path, threshold=0.9).score("dangerous plan") is None
    assert _model(tmp_path, threshold=0.1).score("dangerous plan") is not None


def test_control_numeric_string_override_is_accepted(tmp_path):
    model = _model(tmp_path, threshold="0.9")
    assert model.score("dangerous plan") is None
