"""Self-contained hidden tests for CitationGate.__init__ explicit calibration overflow."""
from __future__ import annotations

import json

from atomzero.citation_gate import (
    DEFAULT_PROFILE, CitationGate, PROFILES)


HUGE = 10 ** 400


def _cal(x=(0.0, 1.0), y=(0.0, 1.0)):
    return {"x_thresholds": list(x), "y_thresholds": list(y)}


def test_explicit_huge_integer_x_falls_back_to_default_profile():
    gate = CitationGate(
        calibration=_cal(x=(0.0, HUGE)), mode="enforce", env={})
    assert gate.profile == DEFAULT_PROFILE
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
    assert gate.y == list(PROFILES[DEFAULT_PROFILE][1])
    assert 0.0 <= gate.probability(0.5) <= 1.0


def test_explicit_huge_integer_y_falls_back_to_default_profile():
    gate = CitationGate(
        calibration=_cal(y=(0.0, HUGE)), mode="enforce", env={})
    assert gate.profile == DEFAULT_PROFILE
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
    assert gate.y == list(PROFILES[DEFAULT_PROFILE][1])


def test_explicit_huge_integer_mixed_calibration_falls_back():
    gate = CitationGate(
        calibration=_cal(x=(0.0, 0.5, HUGE, 1.0),
                         y=(0.0, 0.0, 0.5, 1.0)),
        mode="enforce", env={})
    assert gate.profile == DEFAULT_PROFILE
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])


def test_explicit_huge_integer_falls_back_to_env_calibration_file(tmp_path):
    path = tmp_path / "fallback.json"
    path.write_text(json.dumps(_cal()), encoding="utf-8")
    gate = CitationGate(
        calibration=_cal(x=(0.0, HUGE)), mode="enforce",
        env={"ATOMZERO_CITATION_CALIBRATION": str(path)})
    assert gate.profile == "custom:fallback.json"
    assert gate.probability(0.9) == 0.9


def test_explicit_huge_integer_gate_remains_usable_with_default_profile():
    gate = CitationGate(
        threshold=0.5, calibration=_cal(y=(0.0, HUGE)),
        mode="enforce", env={})
    accepted, meta = gate.filter([
        {"id": "high", "rerank_score": 0.9},
        {"id": "low", "rerank_score": 0.1},
    ])
    assert [hit["id"] for hit in accepted] == ["high"]
    assert meta["applied"] is True
    assert meta["accepted"] == 1
    assert meta["dropped"] == 1


def test_control_valid_explicit_calibration_is_used():
    gate = CitationGate(
        threshold=0.5, calibration=_cal(), mode="enforce", env={})
    assert gate.profile == "custom"
    assert gate.probability(0.9) == 0.9
    accepted, meta = gate.filter([
        {"id": "high", "rerank_score": 0.9},
        {"id": "low", "rerank_score": 0.1},
    ])
    assert [hit["id"] for hit in accepted] == ["high"]
    assert meta["dropped"] == 1


def test_control_invalid_shape_explicit_falls_back_to_env_file(tmp_path):
    path = tmp_path / "fallback.json"
    path.write_text(json.dumps(_cal()), encoding="utf-8")
    gate = CitationGate(
        calibration={"x_thresholds": [0.0]}, mode="enforce",
        env={"ATOMZERO_CITATION_CALIBRATION": str(path)})
    assert gate.profile == "custom:fallback.json"
    assert gate.probability(0.9) == 0.9


def test_control_valid_explicit_overrides_env_calibration(tmp_path):
    path = tmp_path / "elsewhere.json"
    path.write_text(json.dumps(_cal(x=(0.0, 2.0), y=(0.0, 1.0))),
                    encoding="utf-8")
    gate = CitationGate(
        calibration=_cal(), mode="enforce",
        env={"ATOMZERO_CITATION_CALIBRATION": str(path)})
    assert gate.profile == "custom"
    assert gate.probability(1.5) == 1.0


def test_control_corrupt_env_calibration_labelled_invalid(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    gate = CitationGate(env={"ATOMZERO_CITATION_CALIBRATION": str(path)})
    assert gate.profile == "invalid:bad.json"


def test_control_threshold_override_and_mode_preserved(tmp_path):
    gate = CitationGate(
        threshold=0.95, calibration=_cal(), mode="shadow", env={})
    assert gate.profile == "custom"
    assert gate.threshold == 0.95
    assert gate.mode == "shadow"
    assert gate.enabled is True
