"""Hidden tests for citation_gate._parse_threshold numeric overflow fallback.

Defect: _parse_threshold catches (TypeError, ValueError) around float(value).
An oversized Python int such as 10**400 raises OverflowError from float(), so
CitationGate(threshold=10**400) crashes instead of falling back to the default
threshold (0.5) the way NaN/inf/strings/None already do.
"""
from __future__ import annotations

import pytest

from atomzero.citation_gate import (
    DEFAULT_PROFILE,
    PROFILES,
    CitationGate,
    _parse_threshold,
)

HUGE = 10 ** 400


def _identity_calibration():
    return {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}


def test_parse_threshold_huge_positive_int_uses_default():
    assert _parse_threshold(HUGE, 0.5) == 0.5


def test_parse_threshold_huge_negative_int_uses_default():
    assert _parse_threshold(-HUGE, 0.5) == 0.5


def test_parse_threshold_huge_int_uses_custom_default():
    assert _parse_threshold(HUGE, 0.25) == 0.25
    assert _parse_threshold(-HUGE, 0.75) == 0.75


def test_gate_explicit_huge_positive_threshold_falls_back():
    gate = CitationGate(threshold=HUGE, env={})
    assert gate.threshold == 0.5
    assert gate.enabled is True


def test_gate_explicit_huge_negative_threshold_falls_back():
    gate = CitationGate(threshold=-HUGE, env={})
    assert gate.threshold == 0.5
    assert gate.enabled is True


def test_gate_env_huge_int_threshold_falls_back():
    gate = CitationGate(env={"ATOMZERO_CITATION_THRESHOLD": HUGE})
    assert gate.threshold == 0.5


def test_gate_huge_threshold_filter_remains_usable():
    gate = CitationGate(
        threshold=HUGE, calibration=_identity_calibration(), env={})
    accepted, meta = gate.filter([
        {"id": "high", "rerank_score": 0.9},
        {"id": "low", "rerank_score": 0.1},
    ])
    assert [hit["id"] for hit in accepted] == ["high"]
    assert meta["applied"] is True
    assert meta["accepted"] == 1
    assert meta["dropped"] == 1


def test_gate_huge_negative_threshold_shadow_mode_usable():
    gate = CitationGate(
        threshold=-HUGE, calibration=_identity_calibration(),
        mode="shadow", env={})
    assert gate.threshold == 0.5
    assert gate.mode == "shadow"
    accepted, meta = gate.filter([
        {"id": "high", "rerank_score": 0.9},
        {"id": "low", "rerank_score": 0.1},
    ])
    assert [hit["id"] for hit in accepted] == ["high", "low"]
    assert meta["shadow"] is True
    assert meta["would_drop"] == 1


def test_control_parse_threshold_valid_and_clamped():
    assert _parse_threshold(0.7, 0.5) == 0.7
    assert _parse_threshold("0.25", 0.5) == 0.25
    assert _parse_threshold(1, 0.5) == 1.0
    assert _parse_threshold(0, 0.5) == 0.0
    assert _parse_threshold("2", 0.5) == 1.0
    assert _parse_threshold("-3", 0.5) == 0.0


def test_control_parse_threshold_invalid_values_fall_back():
    for value in (None, "abc", float("nan"), float("inf"),
                  float("-inf"), []):
        assert _parse_threshold(value, 0.4) == 0.4


def test_control_gate_default_and_explicit_thresholds():
    assert CitationGate(env={}).threshold == 0.5
    assert CitationGate(threshold=0.95, env={}).threshold == 0.95
    assert CitationGate(threshold="0.25", env={}).threshold == 0.25
    assert CitationGate(threshold=5, env={}).threshold == 1.0
    assert CitationGate(threshold=-1, env={}).threshold == 0.0


def test_control_gate_env_threshold_parsing():
    assert CitationGate(
        env={"ATOMZERO_CITATION_THRESHOLD": "0.95"}).threshold == 0.95
    assert CitationGate(
        env={"ATOMZERO_CITATION_THRESHOLD": "nan"}).threshold == 0.5
    assert CitationGate(
        env={"ATOMZERO_CITATION_THRESHOLD": "2"}).threshold == 1.0


def test_control_gate_default_profile_and_probability():
    gate = CitationGate(env={})
    assert gate.profile == DEFAULT_PROFILE
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
    assert gate.y == list(PROFILES[DEFAULT_PROFILE][1])
    assert 0.0 <= gate.probability(0.5) <= 1.0


def test_control_gate_filter_with_valid_threshold_and_calibration():
    gate = CitationGate(
        threshold=0.5, calibration=_identity_calibration(), env={})
    accepted, meta = gate.filter([
        {"id": "high", "rerank_score": 0.9},
        {"id": "low", "rerank_score": 0.1},
    ])
    assert [hit["id"] for hit in accepted] == ["high"]
    assert accepted[0]["citation_probability"] == 0.9
    assert meta["accepted"] == 1
    assert meta["dropped"] == 1


def test_control_gate_modes_and_enabled_unchanged():
    assert CitationGate(mode="off", env={}).enabled is False
    assert CitationGate(mode="shadow", env={}).enabled is True
    assert CitationGate(mode="enforce", env={}).enabled is True
