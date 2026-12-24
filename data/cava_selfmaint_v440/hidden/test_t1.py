"""Hidden audit70 tests: AnswerabilityGate.probability non-finite feature.

Target: atomzero/answerability.py::AnswerabilityGate.probability(). A
non-finite top_embedding feature (NaN/+/-inf from a hit embedding_score) flows
into the linear score; _sigmoid then returns NaN/inf and clamping collapses it
to 1.0 (or 0.0 for -inf), so enforce mode fails open with probability 1.0
instead of treating the non-finite feature as 0.0 like finite controls.

Non-finite features must be treated as 0.0; finite features, missing scores,
mode off and thresholds stay unchanged. CPU-only, deterministic.
"""
from __future__ import annotations

import math

import pytest

from atomzero.answerability import AnswerabilityGate, FEATURE_NAMES

TOP = FEATURE_NAMES.index("top_embedding")


def _hit(embedding_score="missing"):
    hit = {
        "source": "note-1",
        "title": "Launch",
        "section": "Codes",
        "page": None,
        "chunk": "The launch code is L-7781.",
        "rerank_score": 0.9,
        "kind": "document",
        "verified": True,
    }
    if embedding_score != "missing":
        hit["embedding_score"] = embedding_score
    return hit


def _profile(calibration=True, intercept=-0.5):
    coefficients = [0.0] * len(FEATURE_NAMES)
    coefficients[TOP] = 1.0
    profile = {
        "features": list(FEATURE_NAMES),
        "coefficients": coefficients,
        "intercept": intercept,
        "threshold": 0.5,
    }
    if calibration:
        profile["calibration"] = {"x": [0.0, 1.0], "y": [0.0, 1.0]}
    return profile


def _gate(**kwargs):
    kwargs.setdefault("profile", _profile())
    kwargs.setdefault("mode", "enforce")
    return AnswerabilityGate(**kwargs)


QUERY = "what is the launch code?"


def _sigmoid(value):
    return 1.0 / (1.0 + math.exp(-value))


# ---------------------------------------------------------------- defects

def test_defect_nan_embedding_matches_zero_baseline():
    gate = _gate()
    baseline = gate.probability(QUERY, [_hit(0.0)])
    probability = gate.probability(QUERY, [_hit(float("nan"))])
    assert math.isfinite(probability)
    assert probability == pytest.approx(baseline, abs=1e-9)


def test_defect_positive_inf_embedding_matches_zero_baseline():
    gate = _gate()
    baseline = gate.probability(QUERY, [_hit(0.0)])
    probability = gate.probability(QUERY, [_hit(float("inf"))])
    assert probability == pytest.approx(baseline, abs=1e-9)


def test_defect_negative_inf_embedding_matches_zero_baseline():
    gate = _gate()
    baseline = gate.probability(QUERY, [_hit(0.0)])
    probability = gate.probability(QUERY, [_hit(float("-inf"))])
    assert probability == pytest.approx(baseline, abs=1e-9)


def test_defect_string_nan_embedding_matches_zero_baseline():
    gate = _gate()
    baseline = gate.probability(QUERY, [_hit(0.0)])
    assert gate.probability(QUERY, [_hit("nan")]) == pytest.approx(
        baseline, abs=1e-9)


def test_defect_string_inf_embedding_matches_zero_baseline():
    gate = _gate()
    baseline = gate.probability(QUERY, [_hit(0.0)])
    assert gate.probability(QUERY, [_hit("inf")]) == pytest.approx(
        baseline, abs=1e-9)


def test_defect_enforce_nan_embedding_refused_below_threshold():
    gate = _gate(threshold=0.6)
    baseline = gate.probability(QUERY, [_hit(0.0)])
    result = gate.evaluate(QUERY, [_hit(float("nan"))])
    assert result["refused"] is True
    assert result["reason"] == "below_threshold"
    assert result["probability"] == pytest.approx(round(baseline, 4))


def test_defect_enforce_positive_inf_embedding_refused_below_threshold():
    gate = _gate(threshold=0.6)
    baseline = gate.probability(QUERY, [_hit(0.0)])
    result = gate.evaluate(QUERY, [_hit(float("inf"))])
    assert result["refused"] is True
    assert result["reason"] == "below_threshold"
    assert result["probability"] == pytest.approx(round(baseline, 4))


def test_defect_without_calibration_nan_matches_intercept_sigmoid():
    gate = _gate(profile=_profile(calibration=False))
    probability = gate.probability(QUERY, [_hit(float("nan"))])
    assert probability == pytest.approx(_sigmoid(-0.5), abs=1e-9)


# ---------------------------------------------------------------- controls

def test_control_missing_and_none_embedding_match_zero_baseline():
    gate = _gate()
    baseline = gate.probability(QUERY, [_hit(0.0)])
    assert gate.probability(QUERY, [_hit()]) == pytest.approx(
        baseline, abs=1e-9)
    assert gate.probability(QUERY, [_hit(None)]) == pytest.approx(
        baseline, abs=1e-9)


def test_control_finite_embeddings_unchanged():
    gate = _gate()
    assert gate.probability(QUERY, [_hit(0.8)]) == pytest.approx(
        _sigmoid(0.3), abs=1e-9)
    assert gate.probability(QUERY, [_hit(-0.8)]) == pytest.approx(
        _sigmoid(-1.3), abs=1e-9)


def test_control_finite_score_existing_value_unchanged():
    gate = _gate()
    assert gate.probability(QUERY, [_hit(0.8)]) == pytest.approx(
        0.574442516811659, abs=1e-6)


def test_control_mode_off_returns_zero_and_not_applied():
    gate = _gate(mode="off")
    assert gate.probability(QUERY, [_hit(0.8)]) == 0.0
    result = gate.evaluate(QUERY, [_hit(0.8)])
    assert result["applied"] is False
    assert result["refused"] is False
    assert result["reason"] == "disabled"


def test_control_high_finite_embedding_above_threshold():
    gate = _gate(threshold=0.5)
    result = gate.evaluate(QUERY, [_hit(0.8)])
    assert result["refused"] is False
    assert result["reason"] == "above_threshold"
