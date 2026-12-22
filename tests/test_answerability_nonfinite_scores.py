"""Self-contained hidden tests for answerability.extract_features non-finite scores."""
from __future__ import annotations

import math

import pytest

from atomzero.answerability import (
    FEATURE_NAMES, AnswerabilityGate, extract_features)


QUERY = "what is the launch code?"
CHUNK = "The launch code is L-7781. The backup room is B-12."


def _hit(score=None, include=True):
    hit = {"source": "note-1", "title": "Launch", "section": "Codes",
           "chunk": CHUNK}
    if include:
        hit["rerank_score"] = score
    return hit


def _profile(top_coefficient=1.0, intercept=0.0):
    coefficients = [0.0] * len(FEATURE_NAMES)
    coefficients[FEATURE_NAMES.index("top_score")] = top_coefficient
    return {
        "features": list(FEATURE_NAMES),
        "coefficients": coefficients,
        "intercept": intercept,
        "calibration": {"x": [0.0, 1.0], "y": [0.0, 1.0]},
        "threshold": 0.6,
    }


def test_nan_rerank_score_is_treated_as_zero():
    features = extract_features(QUERY, [_hit(float("nan"))])
    assert all(math.isfinite(value) for value in features.values())
    assert features["top_score"] == 0.0
    assert features["second_score"] == 0.0
    assert features["above_05"] == 0.0


def test_positive_inf_rerank_score_is_treated_as_zero():
    features = extract_features(QUERY, [_hit(float("inf"))])
    assert all(math.isfinite(value) for value in features.values())
    assert features["top_score"] == 0.0
    assert features["above_05"] == 0.0
    assert features["above_07"] == 0.0


def test_negative_inf_rerank_score_is_treated_as_zero():
    features = extract_features(QUERY, [_hit(float("-inf"))])
    assert all(math.isfinite(value) for value in features.values())
    assert features["top_score"] == 0.0
    assert features["score_margin"] == 0.0


def test_nan_string_rerank_score_is_treated_as_zero():
    features = extract_features(QUERY, [_hit("nan")])
    assert all(math.isfinite(value) for value in features.values())
    assert features["top_score"] == 0.0


def test_mixed_valid_and_nonfinite_scores_keep_valid_top_score():
    features = extract_features(
        QUERY, [_hit(0.8), _hit(float("nan")), _hit(float("inf"))])
    assert all(math.isfinite(value) for value in features.values())
    assert features["top_score"] == pytest.approx(0.8)
    assert features["second_score"] == 0.0
    assert features["score_margin"] == pytest.approx(0.8)
    assert features["above_05"] == 1.0
    assert features["above_07"] == 1.0


def test_gate_nan_score_matches_zero_score_and_refuses():
    gate = AnswerabilityGate(
        profile=_profile(), threshold=0.6, mode="enforce", env={})
    zero = gate.evaluate(QUERY, [_hit(0.0)])
    bad = gate.evaluate(QUERY, [_hit(float("nan"))])
    assert zero["probability"] == pytest.approx(0.5)
    assert bad["probability"] == pytest.approx(0.5)
    assert zero["refused"] is True
    assert bad["refused"] is True
    assert bad["reason"] == "below_threshold"


def test_gate_positive_inf_score_matches_zero_score_and_refuses():
    gate = AnswerabilityGate(
        profile=_profile(), threshold=0.6, mode="enforce", env={})
    bad = gate.evaluate(QUERY, [_hit(float("inf"))])
    assert bad["probability"] == pytest.approx(0.5)
    assert bad["refused"] is True


def test_control_valid_scores_preserved():
    features = extract_features(QUERY, [_hit(0.8), _hit(0.3)])
    assert features["top_score"] == pytest.approx(0.8)
    assert features["second_score"] == pytest.approx(0.3)
    assert features["score_margin"] == pytest.approx(0.5)
    assert features["above_05"] == 1.0
    assert features["above_07"] == 1.0
    assert all(math.isfinite(value) for value in features.values())


def test_control_numeric_string_missing_and_invalid_scores():
    numeric = extract_features(QUERY, [_hit("0.6")])
    missing = extract_features(QUERY, [_hit(include=False)])
    invalid = extract_features(QUERY, [_hit("not-a-number")])
    assert numeric["top_score"] == pytest.approx(0.6)
    assert numeric["above_05"] == 1.0
    assert missing["top_score"] == 0.0
    assert invalid["top_score"] == 0.0


def test_control_feature_keys_complete_and_finite():
    features = extract_features(QUERY, [_hit(0.9)])
    assert set(features) == set(FEATURE_NAMES)
    assert all(isinstance(value, float) for value in features.values())
    assert all(math.isfinite(value) for value in features.values())


def test_control_gate_valid_score_probability_unchanged():
    gate = AnswerabilityGate(
        profile=_profile(intercept=-0.5), threshold=0.5,
        mode="enforce", env={})
    probability = gate.probability(QUERY, [_hit(0.9)])
    expected = 1.0 / (1.0 + math.exp(-0.4))
    assert probability == pytest.approx(expected, abs=1e-9)
    result = gate.evaluate(QUERY, [_hit(0.9)])
    assert result["applied"] is True
    assert result["refused"] is False
    assert result["reason"] == "above_threshold"
