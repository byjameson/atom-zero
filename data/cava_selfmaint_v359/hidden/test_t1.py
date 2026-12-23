"""Hidden tests for skills._validate_skill max_chunks strict integer validation.

Defect: max_chunks is converted with bare int(), so booleans, floats and
numeric strings are silently coerced (True -> 1, 3.9 -> 3, "5" -> 5), while
int(float("inf")) raises OverflowError instead of SkillError. max_chunks must
be a real JSON integer (not bool), clamped to 1..12.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.skills import (
    SkillError,
    SkillRegistry,
    _validate_skill,
)


def _skill(**overrides):
    data = {
        "name": "daily-brief",
        "description": "test skill",
        "triggers": ["daily brief"],
        "prompt": "Request: {query}\nContext:\n{context}",
        "use_context": True,
        "max_chunks": 3,
        "provider": True,
    }
    data.update(overrides)
    return data


def _validate(data):
    return _validate_skill(data, Path("skill.json"))


def _write_skill(folder, **overrides):
    path = folder / "daily-brief.json"
    path.write_text(json.dumps(_skill(**overrides)), encoding="utf-8")
    return path


def test_validate_skill_rejects_bool_true_max_chunks():
    with pytest.raises(SkillError):
        _validate(_skill(max_chunks=True))


def test_validate_skill_rejects_bool_false_max_chunks():
    with pytest.raises(SkillError):
        _validate(_skill(max_chunks=False))


def test_validate_skill_rejects_fractional_float_max_chunks():
    with pytest.raises(SkillError):
        _validate(_skill(max_chunks=3.9))


def test_validate_skill_rejects_whole_float_max_chunks():
    with pytest.raises(SkillError):
        _validate(_skill(max_chunks=3.0))


def test_validate_skill_rejects_numeric_string_max_chunks():
    with pytest.raises(SkillError):
        _validate(_skill(max_chunks="5"))


def test_validate_skill_rejects_infinite_float_max_chunks():
    with pytest.raises(SkillError):
        _validate(_skill(max_chunks=float("inf")))


def test_from_dir_rejects_float_max_chunks(tmp_path):
    _write_skill(tmp_path, max_chunks=2.5)
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_from_dir_rejects_bool_max_chunks(tmp_path):
    _write_skill(tmp_path, max_chunks=True)
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_control_valid_integer_max_chunks_and_clamping():
    for value, expected in ((1, 1), (4, 4), (12, 12),
                            (20, 12), (0, 1), (-5, 1)):
        assert _validate(_skill(max_chunks=value))["max_chunks"] == expected
    data = _skill()
    data.pop("max_chunks")
    assert _validate(data)["max_chunks"] == 4


def test_control_valid_skill_loads_matches_and_renders(tmp_path):
    _write_skill(tmp_path, max_chunks=3)
    registry = SkillRegistry.from_dir(tmp_path)
    skill = registry.match("please give me a daily brief")
    assert skill is not None
    assert skill["name"] == "daily-brief"
    assert skill["max_chunks"] == 3
    listed = registry.list()
    assert listed[0]["name"] == "daily-brief"
    assert "_compiled" not in listed[0]


def test_control_other_skill_validation_unchanged():
    with pytest.raises(SkillError):
        _validate(_skill(triggers=[]))
    with pytest.raises(SkillError):
        _validate(_skill(triggers=["re:["]))
    with pytest.raises(SkillError):
        _validate(_skill(prompt=""))
    with pytest.raises(SkillError):
        _validate(_skill(name=123))
    with pytest.raises(SkillError):
        _validate(_skill(use_context="maybe"))
