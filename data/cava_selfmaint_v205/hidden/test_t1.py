"""Hidden tests for skills._validate_skill name type validation."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.skills import SkillError, SkillRegistry, _validate_skill


def payload(name):
    return {"name": name, "triggers": ["ab"], "prompt": "P: {query}"}


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_validate_skill_rejects_non_string_names(bad):
    with pytest.raises(SkillError):
        _validate_skill(payload(bad), Path("bad.json"))


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_from_dir_rejects_non_string_names(tmp_path, bad):
    (tmp_path / "bad.json").write_text(
        json.dumps(payload(bad)), encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_control_valid_string_names_trim_and_load(tmp_path):
    skill = _validate_skill(payload(" daily_brief-1 "), Path("good.json"))
    assert skill["name"] == "daily_brief-1"
    (tmp_path / "good.json").write_text(
        json.dumps(payload("daily-brief")), encoding="utf-8")
    registry = SkillRegistry.from_dir(tmp_path)
    assert [item["name"] for item in registry.list()] == ["daily-brief"]


@pytest.mark.parametrize("bad", ["", "   ", "bad name", "bad.name", "x" * 65])
def test_control_string_name_validation_is_unchanged(bad):
    with pytest.raises(SkillError):
        _validate_skill(payload(bad), Path("bad.json"))


def test_control_other_skill_validation_is_unchanged():
    with pytest.raises(SkillError):
        _validate_skill(
            {"name": "good", "triggers": [], "prompt": "p"},
            Path("bad.json"))
    with pytest.raises(SkillError):
        _validate_skill(
            {"name": "good", "triggers": ["ab"], "prompt": ""},
            Path("bad.json"))
    with pytest.raises(SkillError):
        _validate_skill(
            {"name": "good", "triggers": ["ab"], "prompt": "p",
             "enabled": "maybe"},
            Path("bad.json"))
    skill = _validate_skill(
        {"name": "good", "triggers": ["ab"], "prompt": "p",
         "provider": "false", "use_context": "0"},
        Path("good.json"))
    assert skill["provider"] is False
    assert skill["use_context"] is False
