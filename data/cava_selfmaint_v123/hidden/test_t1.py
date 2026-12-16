import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.answerability import FEATURE_NAMES, AnswerabilityGate


def profile(intercept=0.0, threshold=0.5):
    return {
        "features": list(FEATURE_NAMES),
        "coefficients": [0.0] * len(FEATURE_NAMES),
        "intercept": intercept,
        "calibration": {"x": [0.0, 1.0], "y": [0.0, 1.0]},
        "threshold": threshold,
    }


def test_disabled_enforce_gate_does_not_refuse_without_a_profile():
    gate = AnswerabilityGate(mode="enforce", env={})
    assert gate.enabled is False
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is False
    assert result["refused"] is False
    assert result["reason"] == "no_profile"
    assert result["profile"] == "no_profile"
    assert result["probability"] == 0.0
    assert result["mode"] == "enforce"
    assert result["threshold"] == 0.5


def test_off_gate_reports_disabled_not_below_threshold():
    gate = AnswerabilityGate(profile=profile(-20.0), mode="off", env={})
    assert gate.enabled is False
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is False
    assert result["refused"] is False
    assert result["reason"] == "disabled"
    assert result["profile"] == "disabled"


def test_shadow_gate_without_profile_does_not_refuse():
    gate = AnswerabilityGate(mode="shadow", env={})
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is False
    assert result["refused"] is False
    assert result["reason"] == "no_profile"
    assert result["profile"] == "no_profile"


def test_enabled_enforce_gate_still_refuses_below_threshold():
    gate = AnswerabilityGate(profile=profile(-20.0), mode="enforce", env={})
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is True
    assert result["refused"] is True
    assert result["reason"] == "below_threshold"
    assert result["profile"] == "ready"
    assert result["probability"] < result["threshold"]


def test_enabled_shadow_gate_still_keeps_the_answer():
    gate = AnswerabilityGate(profile=profile(-20.0), mode="shadow", env={})
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is True
    assert result["refused"] is False
    assert result["reason"] == "below_threshold"
    assert result["profile"] == "ready"


def test_enabled_enforce_gate_still_accepts_above_threshold():
    gate = AnswerabilityGate(profile=profile(20.0), mode="enforce", env={})
    result = gate.evaluate("what is the launch code?", [])
    assert result["applied"] is True
    assert result["refused"] is False
    assert result["reason"] == "above_threshold"
    assert result["profile"] == "ready"
    assert result["probability"] >= result["threshold"]
