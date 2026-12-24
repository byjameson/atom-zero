"""Hidden audit73 tests: answerability.load_profile deep JSON recursion.

Target: atomzero/answerability.py::load_profile(). json.loads runs without a
RecursionError guard, so deeply nested JSON raises RecursionError, escaping
load_profile and AnswerabilityGate.__init__'s malformed-profile fallback
(invalid_profile) and answerability_gate_from_env instead of returning a
disabled gate. Deep JSON must raise ValueError; gates/env must disable
cleanly; valid profiles, malformed JSON, non-object JSON, missing files and
mode="off" stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.answerability import (FEATURE_NAMES, AnswerabilityGate,
                                    answerability_gate_from_env,
                                    load_profile)


def _deep_array(path: Path) -> Path:
    path.write_text("[" * 1200 + "]" * 1200, encoding="utf-8")
    return path


def _deep_object(path: Path) -> Path:
    path.write_text('{"a":' * 1200 + "1" + "}" * 1200, encoding="utf-8")
    return path


def _valid_profile() -> dict:
    return {
        "features": list(FEATURE_NAMES),
        "coefficients": [0.0] * len(FEATURE_NAMES),
        "intercept": 0.0,
    }


# ---------------------------------------------------------------- defects

def test_defect_load_profile_deep_array_raises_value_error(tmp_path):
    path = _deep_array(tmp_path / "deep_array.json")
    with pytest.raises(ValueError, match="nested too deeply"):
        load_profile(path)


def test_defect_load_profile_deep_object_raises_value_error(tmp_path):
    path = _deep_object(tmp_path / "deep_object.json")
    with pytest.raises(ValueError, match="nested too deeply"):
        load_profile(str(path))


def test_defect_gate_with_deep_profile_path_disables_cleanly(tmp_path):
    path = _deep_array(tmp_path / "deep.json")
    gate = AnswerabilityGate(profile=str(path), mode="shadow", env={})
    assert gate.enabled is False
    assert gate.profile is None
    assert gate.reason.startswith("invalid_profile:")


def test_defect_gate_with_deep_profile_path_object_disables_cleanly(tmp_path):
    path = _deep_object(tmp_path / "deep.json")
    gate = AnswerabilityGate(profile=path, mode="enforce", env={})
    assert gate.enabled is False
    assert gate.profile is None
    assert gate.reason.startswith("invalid_profile:")


def test_defect_gate_evaluate_with_deep_profile_returns_disabled_result(tmp_path):
    path = _deep_array(tmp_path / "deep.json")
    gate = AnswerabilityGate(profile=str(path), mode="enforce", env={})
    result = gate.evaluate("What is the capital?", [])
    assert result["applied"] is False
    assert result["refused"] is False
    assert result["probability"] == 0.0
    assert result["reason"] == "invalid_profile: answerability profile is nested too deeply"


def test_defect_answerability_gate_from_env_deep_profile_returns_none(tmp_path):
    path = _deep_array(tmp_path / "deep.json")
    gate = answerability_gate_from_env({
        "ATOMZERO_ANSWERABILITY_GATE": "shadow",
        "ATOMZERO_ANSWERABILITY_PROFILE": str(path),
    })
    assert gate is None


# ---------------------------------------------------------------- controls

def test_control_valid_profile_loads_and_gate_enabled(tmp_path):
    path = tmp_path / "valid.json"
    path.write_text(json.dumps(_valid_profile()), encoding="utf-8")
    loaded = load_profile(path)
    assert loaded["features"] == list(FEATURE_NAMES)
    assert loaded["coefficients"] == [0.0] * len(FEATURE_NAMES)
    assert loaded["intercept"] == 0.0
    assert loaded["calibration"] == {"x": [], "y": []}
    gate = AnswerabilityGate(profile=str(path), mode="shadow", env={})
    assert gate.enabled is True
    assert gate.reason == "ready"
    assert gate.threshold == 0.5


def test_control_malformed_and_non_object_json_unchanged(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_profile(bad)
    gate = AnswerabilityGate(profile=str(bad), mode="shadow", env={})
    assert gate.enabled is False
    assert gate.reason.startswith("invalid_profile:")
    arr = tmp_path / "array.json"
    arr.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ValueError, match="must be an object"):
        load_profile(arr)


def test_control_missing_profile_and_mode_off_unchanged(tmp_path):
    missing = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        load_profile(missing)
    gate = AnswerabilityGate(profile=str(missing), mode="shadow", env={})
    assert gate.enabled is False
    assert gate.reason.startswith("invalid_profile:")
    deep = _deep_array(tmp_path / "deep.json")
    off = AnswerabilityGate(profile=str(deep), mode="off", env={})
    assert off.enabled is False
    assert off.reason == "disabled"
    assert answerability_gate_from_env({
        "ATOMZERO_ANSWERABILITY_GATE": "off",
        "ATOMZERO_ANSWERABILITY_PROFILE": str(deep),
    }) is None
