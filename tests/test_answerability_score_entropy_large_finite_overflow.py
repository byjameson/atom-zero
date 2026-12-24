"""Hidden audit79 tests: answerability._score_entropy large finite overflow.

Target: atomzero/answerability.py::_score_entropy. Python sum values such as
[1e308, 1e308] overflows to inf, so each probability underflows to 0.0 and the
entropy collapses to 0.0 instead of the normalized uniform entropy ~1.0.
Large finite scores must be normalized without overflow; non-finite or
malformed scores must not crash; ordinary distributions stay unchanged.
"""
from __future__ import annotations

import math

import pytest

from atomzero.answerability import _score_entropy, extract_features


# ---------------------------------------------------------------- defects

def test_defect_equal_huge_scores_uniform_entropy():
    assert _score_entropy([1e308, 1e308]) > 0.999


def test_defect_equal_huge_scores_match_unit_scores():
    assert _score_entropy([1e308, 1e308]) == pytest.approx(
        _score_entropy([1.0, 1.0]), abs=1e-6)


def test_defect_mixed_huge_scores_scale_invariant():
    huge = _score_entropy([1.7e308, 1e307])
    assert huge == pytest.approx(_score_entropy([17.0, 1.0]), abs=1e-6)


def test_defect_four_huge_equal_scores_uniform():
    assert _score_entropy([1.5e308] * 4) > 0.999


def test_defect_non_numeric_score_coerced_not_crash():
    assert _score_entropy(["bad", 1.0, 1.0]) == pytest.approx(
        _score_entropy([0.0, 1.0, 1.0]), abs=1e-9)


def test_defect_extract_features_huge_rerank_scores_entropy():
    hits = [
        {"chunk": "alpha beta", "rerank_score": 1e308},
        {"chunk": "gamma delta", "rerank_score": 1e308},
    ]
    features = extract_features("what is alpha", hits)
    assert features["score_entropy"] > 0.999


# ---------------------------------------------------------------- controls

def test_control_equal_unit_scores_uniform():
    assert _score_entropy([1.0, 1.0]) == pytest.approx(1.0, abs=1e-9)


def test_control_single_zero_empty_unchanged():
    assert _score_entropy([]) == 0.0
    assert _score_entropy([5.0]) == 0.0
    assert _score_entropy([0.0, 0.0]) == 0.0


def test_control_negative_scores_clamped_unchanged():
    assert _score_entropy([-5.0, 1.0, 1.0]) == pytest.approx(
        _score_entropy([0.0, 1.0, 1.0]), abs=1e-9)
    assert _score_entropy([-1.0, -2.0]) == 0.0


def test_control_moderate_scale_invariance():
    assert _score_entropy([10.0, 20.0, 30.0]) == pytest.approx(
        _score_entropy([1.0, 2.0, 3.0]), abs=1e-9)


def test_control_nonfinite_inputs_finite_result():
    for values in (
        [float("nan"), 1.0],
        [float("inf"), 1.0],
        [float("-inf"), 1.0],
        [float("inf"), float("inf")],
    ):
        result = _score_entropy(values)
        assert math.isfinite(result)
        assert 0.0 <= result <= 1.0


def test_control_skewed_distribution_low_entropy():
    assert _score_entropy([1.0, 0.001, 0.001]) < 0.1
