"""Hidden tests for AnswerabilityGate non-finite threshold handling.

Defect: float("nan")/float("inf")/float("-inf") thresholds were accepted and
then passed through max(0.0, min(1.0, value)), turning nan/inf into 1.0 and
-inf into 0.0 instead of falling back to the profile threshold or 0.5.
"""
from __future__ import annotations

from atomzero.answerability import (
    ENV_THRESHOLD,
    FEATURE_NAMES,
    AnswerabilityGate,
)


def _profile(threshold=None):
    data = {
        "features": list(FEATURE_NAMES),
        "coefficients": [0.0] * len(FEATURE_NAMES),
        "intercept": 0.0,
    }
    if threshold is not None:
        data["threshold"] = threshold
    return data


def test_nan_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=float("nan"))
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_positive_inf_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=float("inf"))
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_negative_inf_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=float("-inf"))
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_env_nan_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow",
        env={ENV_THRESHOLD: "nan"}, threshold=None)
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_env_inf_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow",
        env={ENV_THRESHOLD: "inf"}, threshold=None)
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_profile_nan_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(threshold=float("nan")), mode="shadow", env={})
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_profile_inf_threshold_falls_back_to_default():
    gate = AnswerabilityGate(
        profile=_profile(threshold=float("inf")), mode="shadow", env={})
    assert gate.enabled is True
    assert gate.threshold == 0.5


def test_explicit_nan_threshold_falls_back_to_valid_profile_threshold():
    gate = AnswerabilityGate(
        profile=_profile(threshold=0.7), mode="shadow", env={},
        threshold=float("nan"))
    assert gate.enabled is True
    assert gate.threshold == 0.7


def test_control_explicit_finite_threshold_is_used():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=0.3)
    assert gate.threshold == 0.3


def test_control_env_finite_threshold_is_used():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow",
        env={ENV_THRESHOLD: "0.4"}, threshold=None)
    assert gate.threshold == 0.4


def test_control_profile_threshold_is_used_when_explicit_is_absent():
    gate = AnswerabilityGate(
        profile=_profile(threshold=0.7), mode="shadow", env={})
    assert gate.threshold == 0.7


def test_control_finite_out_of_range_thresholds_are_still_clamped():
    high = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=2.0)
    low = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=-1.0)
    assert high.threshold == 1.0
    assert low.threshold == 0.0


def test_control_invalid_string_threshold_falls_back_to_profile_or_default():
    default = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold="abc")
    profiled = AnswerabilityGate(
        profile=_profile(threshold=0.7), mode="shadow", env={},
        threshold="abc")
    assert default.threshold == 0.5
    assert profiled.threshold == 0.7


def test_control_null_threshold_uses_default_and_gate_is_ready():
    gate = AnswerabilityGate(
        profile=_profile(), mode="shadow", env={}, threshold=None)
    assert gate.enabled is True
    assert gate.reason == "ready"
    assert gate.threshold == 0.5
