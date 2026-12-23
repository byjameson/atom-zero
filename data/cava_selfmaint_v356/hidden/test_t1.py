"""Hidden tests for answerability._normalize_profile prevalence overflow.

Defect: prevalence values are converted with float(value) while the except
clause catches only TypeError and ValueError. An oversized JSON integer such
as 10**400 raises OverflowError out of load_profile and out of
AnswerabilityGate.__init__ instead of raising ValueError / disabling the gate
with an invalid_profile reason.
"""
from __future__ import annotations

import json
import math

import pytest

from atomzero.answerability import (
    FEATURE_NAMES,
    AnswerabilityGate,
    load_profile,
)


HUGE = 10 ** 400


def _profile(prevalence=None, *, include_prevalence=True):
    data = {
        "features": list(FEATURE_NAMES),
        "coefficients": [0.0] * len(FEATURE_NAMES),
        "intercept": -0.5,
        "calibration": {"x": [0.0, 1.0], "y": [0.0, 1.0]},
        "threshold": 0.5,
    }
    if include_prevalence:
        data["prevalence"] = (
            {"calibration": 0.5, "target": 0.25}
            if prevalence is None else prevalence)
    return data


def _write(tmp_path, data, name="profile.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_profile_rejects_huge_positive_int_prevalence(tmp_path):
    path = _write(tmp_path, _profile({"calibration": HUGE}))
    with pytest.raises(ValueError):
        load_profile(path)


def test_load_profile_rejects_huge_negative_int_prevalence(tmp_path):
    path = _write(tmp_path, _profile({"target": -HUGE}))
    with pytest.raises(ValueError):
        load_profile(path)


def test_load_profile_rejects_mixed_huge_int_prevalence(tmp_path):
    path = _write(tmp_path, _profile({
        "calibration": 0.5, "target": HUGE}))
    with pytest.raises(ValueError):
        load_profile(path)


def test_gate_disables_on_huge_int_prevalence_profile():
    gate = AnswerabilityGate(
        profile=_profile({"calibration": HUGE}),
        mode="shadow", env={})
    assert gate.enabled is False
    assert gate.reason.startswith("invalid_profile")


def test_gate_disables_on_huge_int_prevalence_file(tmp_path):
    path = _write(tmp_path, _profile({"target": HUGE}))
    gate = AnswerabilityGate(profile=path, mode="enforce", env={})
    assert gate.enabled is False
    assert gate.reason.startswith("invalid_profile")


def test_control_valid_prevalence_profile_roundtrip_and_probability(tmp_path):
    path = _write(tmp_path, _profile())
    loaded = load_profile(path)
    assert loaded["prevalence"] == {"calibration": 0.5, "target": 0.25}
    gate = AnswerabilityGate(profile=path, mode="shadow", env={})
    assert gate.enabled is True
    assert gate.reason == "ready"
    probability = gate.probability(
        "what is the launch code?",
        [{"chunk": "The launch code is L-7781.", "rerank_score": 0.9}])
    assert math.isfinite(probability)
    assert 0.0 <= probability <= 1.0


def test_control_numeric_string_prevalence_still_accepted(tmp_path):
    path = _write(tmp_path, _profile({
        "calibration": "0.4", "target": "0.2"}))
    loaded = load_profile(path)
    assert loaded["prevalence"] == {"calibration": 0.4, "target": 0.2}


def test_control_malformed_prevalence_still_rejected(tmp_path):
    for index, prevalence in enumerate((
            "not-an-object", {"calibration": "bad"}, {"calibration": 1.5},
            {"target": float("nan")}, {"target": float("inf")})):
        path = _write(
            tmp_path, _profile(prevalence), name=f"bad_{index}.json")
        with pytest.raises(ValueError):
            load_profile(path)
        gate = AnswerabilityGate(
            profile=_profile(prevalence), mode="shadow", env={})
        assert gate.enabled is False
        assert gate.reason.startswith("invalid_profile")


def test_control_profile_without_prevalence_still_valid(tmp_path):
    path = _write(tmp_path, _profile(include_prevalence=False))
    loaded = load_profile(path)
    assert "prevalence" not in loaded
    gate = AnswerabilityGate(profile=path, mode="shadow", env={})
    assert gate.enabled is True


def test_control_other_profile_validation_unchanged(tmp_path):
    bad_feature = _profile()
    bad_feature["features"] = ["wrong"]
    bad_coeff = _profile()
    bad_coeff["coefficients"] = [1.0]
    for index, data in enumerate((bad_feature, bad_coeff)):
        path = _write(tmp_path, data, name=f"bad_shape_{index}.json")
        with pytest.raises(ValueError):
            load_profile(path)
