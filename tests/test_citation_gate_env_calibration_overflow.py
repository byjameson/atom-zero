"""Hidden tests for citation_gate env calibration huge integer overflow.

Defect: _load_calibration catches (OSError, ValueError, TypeError) but
_normalize_calibration converts JSON numbers with float(value).  A calibration
file containing a huge integer threshold (for example 10**400) raises
OverflowError, which escapes CitationGate.__init__ instead of falling back to
the default profile with an invalid:<filename> label.
"""
from __future__ import annotations

import json

import pytest

from atomzero.citation_gate import (
    DEFAULT_PROFILE, ENV_CALIBRATION, PROFILES, CitationGate,
    _load_calibration)


HUGE = 10 ** 400


def _cal(x=(0.0, 1.0), y=(0.0, 1.0)):
    return {"x_thresholds": list(x), "y_thresholds": list(y)}


def _write(tmp_path, name, data):
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_calibration_huge_integer_x_returns_none(tmp_path):
    path = _write(tmp_path, "huge_x.json", _cal(x=(0.0, HUGE)))
    assert _load_calibration(str(path)) == (None, "")


def test_load_calibration_huge_integer_y_returns_none(tmp_path):
    path = _write(tmp_path, "huge_y.json", _cal(y=(0.0, HUGE)))
    assert _load_calibration(str(path)) == (None, "")


def test_env_huge_integer_x_falls_back_to_default_profile(tmp_path):
    path = _write(tmp_path, "huge_x.json", _cal(x=(0.0, HUGE)))
    gate = CitationGate(env={ENV_CALIBRATION: str(path)})
    assert gate.profile == f"invalid:{path.name}"
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
    assert gate.y == list(PROFILES[DEFAULT_PROFILE][1])
    assert 0.0 <= gate.probability(0.5) <= 1.0


def test_env_huge_integer_y_falls_back_and_filter_stays_usable(tmp_path):
    path = _write(tmp_path, "huge_y.json", _cal(y=(0.0, HUGE)))
    gate = CitationGate(threshold=0.5, env={ENV_CALIBRATION: str(path)})
    assert gate.profile == f"invalid:{path.name}"
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
    assert gate.y == list(PROFILES[DEFAULT_PROFILE][1])
    accepted, meta = gate.filter([
        {"id": "high", "rerank_score": 0.9},
        {"id": "low", "rerank_score": 0.1},
    ])
    assert [hit["id"] for hit in accepted] == ["high"]
    assert meta["applied"] is True
    assert meta["dropped"] == 1


def test_env_huge_integer_mixed_calibration_falls_back(tmp_path):
    path = _write(tmp_path, "mixed.json", _cal(
        x=(0.0, 0.5, HUGE, 1.0), y=(0.0, 0.0, 0.5, 1.0)))
    gate = CitationGate(env={ENV_CALIBRATION: str(path)})
    assert gate.profile == f"invalid:{path.name}"
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])


def test_control_valid_env_calibration_is_used(tmp_path):
    path = _write(tmp_path, "valid.json", _cal())
    gate = CitationGate(env={ENV_CALIBRATION: str(path)})
    assert gate.profile == f"custom:{path.name}"
    assert gate.probability(0.9) == 0.9


def test_control_corrupt_missing_and_non_utf8_env_calibration(tmp_path):
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{not json", encoding="utf-8")
    bad_bytes = tmp_path / "bytes.json"
    bad_bytes.write_bytes(b'{"x_thresholds": [0, 1], "y_thresholds": [0, "\xff"]}')
    for path in (corrupt, tmp_path / "missing.json", bad_bytes):
        gate = CitationGate(env={ENV_CALIBRATION: str(path)})
        assert gate.profile == f"invalid:{path.name}"
        assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
        assert gate.y == list(PROFILES[DEFAULT_PROFILE][1])


def test_control_explicit_valid_calibration_overrides_env_file(tmp_path):
    env_path = _write(tmp_path, "env.json", _cal(x=(0.0, HUGE)))
    gate = CitationGate(
        calibration=_cal(),
        env={ENV_CALIBRATION: str(env_path)})
    assert gate.profile == "custom"
    assert gate.probability(0.9) == 0.9


def test_control_explicit_huge_calibration_still_falls_back(tmp_path):
    gate = CitationGate(calibration=_cal(x=(0.0, HUGE)), env={})
    assert gate.profile == DEFAULT_PROFILE
    assert gate.x == list(PROFILES[DEFAULT_PROFILE][0])
