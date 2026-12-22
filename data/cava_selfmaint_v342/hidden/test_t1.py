"""Hidden tests for citation_gate.CitationGate.probability huge-int overflow.

Defect: probability() converts raw_score with float() and catches only
TypeError and ValueError. An oversized Python int such as 10**400 raises
OverflowError out of probability() instead of returning 0.0 for an invalid
score and clamping the result to 0..1.
"""
from __future__ import annotations

import json
import math

from atomzero.citation_gate import CitationGate


def _identity_gate() -> CitationGate:
    return CitationGate(
        threshold=0.5,
        calibration={"x_thresholds": [0.0, 1.0],
                     "y_thresholds": [0.0, 1.0]},
        env={})


def test_huge_positive_int_returns_zero():
    assert _identity_gate().probability(10 ** 400) == 0.0


def test_huge_negative_int_returns_zero():
    assert _identity_gate().probability(-(10 ** 400)) == 0.0


def test_huge_int_with_default_profile_returns_zero():
    assert CitationGate(env={}).probability(10 ** 400) == 0.0


def test_very_large_shifted_int_returns_zero():
    assert _identity_gate().probability(1 << 2000) == 0.0


def test_huge_int_from_json_payload_returns_zero():
    payload = json.loads('{"score": ' + "9" * 400 + "}")
    assert isinstance(payload["score"], int)
    assert _identity_gate().probability(payload["score"]) == 0.0


def test_control_identity_interpolation_unchanged():
    gate = _identity_gate()
    assert gate.probability(0.25) == 0.25
    assert gate.probability(0.5) == 0.5
    assert gate.probability(0.75) == 0.75


def test_control_finite_scores_outside_range_are_clamped():
    gate = _identity_gate()
    assert gate.probability(-1.0) == 0.0
    assert gate.probability(2.0) == 1.0


def test_control_nonfinite_scores_return_zero():
    gate = _identity_gate()
    for value in (float("nan"), float("inf"), float("-inf")):
        assert gate.probability(value) == 0.0


def test_control_invalid_types_return_zero():
    gate = _identity_gate()
    for value in (None, "bad", [], object()):
        assert gate.probability(value) == 0.0


def test_control_numeric_strings_still_convert():
    gate = _identity_gate()
    assert gate.probability("0.5") == 0.5
    assert gate.probability("1") == 1.0
    assert gate.probability("-1") == 0.0


def test_control_overflowing_float_string_returns_zero():
    gate = _identity_gate()
    assert gate.probability("1e400") == 0.0


def test_control_custom_x_outside_unit_range():
    gate = CitationGate(
        calibration={"x_thresholds": [0.0, 2.0],
                     "y_thresholds": [0.0, 1.0]},
        env={})
    assert gate.probability(1.5) == 0.75
    assert gate.probability(2.0) == 1.0


def test_control_default_profile_stays_in_unit_interval():
    gate = CitationGate(env={})
    for value in (0.0, 0.1, 0.3, 0.5, 0.8, 1.0, 10.0, -10.0):
        probability = gate.probability(value)
        assert math.isfinite(probability)
        assert 0.0 <= probability <= 1.0


def test_control_probability_is_monotonic_and_deterministic():
    gate = CitationGate(env={})
    scores = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    first = [gate.probability(score) for score in scores]
    second = [gate.probability(score) for score in scores]
    assert first == second
    assert all(left <= right for left, right in zip(first, first[1:]))


def test_control_boolean_score_unchanged():
    gate = _identity_gate()
    assert gate.probability(False) == 0.0
    assert gate.probability(True) == 1.0
