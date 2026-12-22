"""Hidden tests for aisc_spec._validated_evidence huge integer metrics.

Defect: a profile JSON may contain a huge integer metric (for example 10**400).
float(raw) raises OverflowError instead of the documented ValueError, so
collect_evidence/build_spec leak the wrong exception type.
"""
from __future__ import annotations

import json

import pytest

from atomzero import aisc_spec


def _profile(**overrides):
    data = {
        "n": 200,
        "brier": 0.11,
        "ece": 0.05,
        "threshold": 0.6,
        "refusal_precision": 0.92,
        "refusal_recall": 0.9,
        "answerable_coverage": 0.85,
        "commit": "abc123",
        "dataset_hash": "deadbeef",
        "calibration_date": "2026-11-23",
        "recalibration_due": "2027-02-21",
    }
    data.update(overrides)
    return data


@pytest.mark.parametrize("key", [
    "brier", "ece", "threshold", "refusal_precision",
    "refusal_recall", "answerable_coverage",
])
def test_huge_integer_metric_raises_value_error(key):
    profile = _profile(**{key: 10 ** 400})
    with pytest.raises(ValueError):
        aisc_spec._validated_evidence(profile, "profile")


def test_build_spec_rejects_huge_integer_metric():
    with pytest.raises(ValueError):
        aisc_spec.build_spec(_profile(brier=10 ** 400))


def test_collect_evidence_rejects_huge_integer_metric(tmp_path):
    path = tmp_path / "profile.json"
    path.write_text(
        json.dumps(_profile(threshold=10 ** 400)), encoding="utf-8")
    with pytest.raises(ValueError):
        aisc_spec.collect_evidence(tmp_path, path)


def test_control_valid_profile_returns_floats_and_n():
    values = aisc_spec._validated_evidence(_profile(), "profile")
    assert values["n"] == 200
    assert values["brier"] == pytest.approx(0.11)
    assert isinstance(values["threshold"], float)


def test_control_integer_zero_and_one_are_accepted():
    values = aisc_spec._validated_evidence(
        _profile(brier=0, ece=1), "profile")
    assert values["brier"] == 0.0
    assert values["ece"] == 1.0


def test_control_bool_and_string_metrics_rejected():
    for bad in (True, "0.5"):
        with pytest.raises(ValueError):
            aisc_spec._validated_evidence(_profile(brier=bad), "profile")


def test_control_out_of_range_and_nonfinite_rejected():
    for bad in (-0.01, 1.01, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            aisc_spec._validated_evidence(_profile(ece=bad), "profile")


def test_control_build_spec_canonical_text():
    text = aisc_spec.build_spec(_profile())
    assert "answerability_brier = 0.110000" in text
    assert "refusal_threshold = 0.600000" in text
    assert "min_refusal_precision = 0.90" in text


def test_control_collect_evidence_valid_profile(tmp_path):
    path = tmp_path / "profile.json"
    path.write_text(
        json.dumps(_profile(created="2026-11-24T12:00:00Z")),
        encoding="utf-8")
    evidence = aisc_spec.collect_evidence(tmp_path, path)
    assert evidence["generated_on"] == "2026-11-24"
    assert evidence["commit"] == "abc123"
    assert evidence["n"] == 200
