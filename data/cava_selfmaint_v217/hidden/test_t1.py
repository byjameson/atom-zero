"""Hidden tests for answerability profile non-finite numeric validation."""
from __future__ import annotations

import pytest

from atomzero.answerability import (
    FEATURE_NAMES, AnswerabilityGate, load_profile)


def _v217_profile():
    return {
        "features": list(FEATURE_NAMES),
        "coefficients": [0.0] * len(FEATURE_NAMES),
        "intercept": 0.0,
        "calibration": {"x": [0.0, 1.0], "y": [0.0, 1.0]},
        "threshold": 0.5,
    }


@pytest.mark.parametrize(("kind", "value"), [
    ("coeff", float("nan")),
    ("coeff", float("inf")),
    ("intercept", float("nan")),
    ("intercept", float("inf")),
    ("cal_x", float("inf")),
    ("cal_y", float("nan")),
    ("cal_y", float("inf")),
    ("cal_y", float("-inf")),
])
def test_non_finite_profile_values_rejected(tmp_path, kind, value):
    import json

    profile = _v217_profile()
    if kind == "coeff":
        profile["coefficients"][0] = value
    elif kind == "intercept":
        profile["intercept"] = value
    elif kind == "cal_x":
        profile["calibration"]["x"] = [0.0, value]
    elif kind == "cal_y":
        profile["calibration"]["y"] = [0.0, value]
    path = tmp_path / "v217_profile.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    with pytest.raises(ValueError):
        load_profile(path)
    gate = AnswerabilityGate(profile=profile, mode="shadow", env={})
    assert gate.enabled is False
    assert gate.reason.startswith("invalid_profile")


def test_control_valid_profile_roundtrip_and_probability():
    profile = _v217_profile()
    profile["coefficients"][0] = 1.25
    profile["intercept"] = -0.5
    profile["calibration"] = {"x": [0.0, 1.0], "y": [0.2, 0.8]}
    gate = AnswerabilityGate(profile=profile, mode="shadow", env={})
    assert gate.enabled is True
    probability = gate.probability(
        "what is the launch code?",
        [{"chunk": "The launch code is L-7781.", "rerank_score": 0.9}])
    assert 0.0 <= probability <= 1.0
    assert probability == probability


def test_control_existing_structure_validation_unchanged(tmp_path):
    import json

    cases = [
        {"features": ["wrong"], "coefficients": [1.0], "intercept": 0.0},
        {"features": list(FEATURE_NAMES), "coefficients": [1.0],
         "intercept": 0.0},
        {"features": list(FEATURE_NAMES),
         "coefficients": [0.0] * len(FEATURE_NAMES), "intercept": 0.0,
         "calibration": [1, 2]},
        {"features": list(FEATURE_NAMES),
         "coefficients": [0.0] * len(FEATURE_NAMES), "intercept": 0.0,
         "calibration": {"x": [0.5, 0.0], "y": [0.0, 1.0]}},
        {"features": list(FEATURE_NAMES),
         "coefficients": [0.0] * len(FEATURE_NAMES), "intercept": 0.0,
         "calibration": {"x": [0.0, 1.0], "y": [0.0]}},
    ]
    for index, data in enumerate(cases):
        path = tmp_path / f"v217_bad_{index}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(ValueError):
            load_profile(path)


def test_control_prevalence_and_method_validation_unchanged(tmp_path):
    import json

    profile = _v217_profile()
    profile["calibration_method"] = "isotonic"
    profile["prevalence"] = {"calibration": 0.5, "target": 0.25}
    path = tmp_path / "v217_valid.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    loaded = load_profile(path)
    assert loaded["calibration_method"] == "isotonic"
    assert loaded["prevalence"] == {"calibration": 0.5, "target": 0.25}

    for prevalence in ({"calibration": 1.5}, {"calibration": "bad"},
                       "not-an-object"):
        bad = _v217_profile()
        bad["prevalence"] = prevalence
        bad_path = tmp_path / "v217_bad_prev.json"
        bad_path.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(ValueError):
            load_profile(bad_path)
