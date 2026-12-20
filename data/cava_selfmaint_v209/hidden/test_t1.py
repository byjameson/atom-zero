"""Hidden tests for skills._validate_recipe non-string name validation."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.skills import ChainRecipeRegistry, SkillError, _validate_recipe


def recipe_payload(name):
    return {"name": name, "steps": ["alpha", "beta"]}


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_validate_recipe_rejects_non_string_names(bad):
    with pytest.raises(SkillError):
        _validate_recipe(recipe_payload(bad), Path("bad.json"))


@pytest.mark.parametrize("bad", [None, 123, -5, True, False, 0])
def test_recipe_registry_rejects_non_string_names(tmp_path, bad):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text(
        json.dumps({"name": bad, "steps": ["alpha"]}), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_valid_string_names_trim_and_load(tmp_path):
    recipe = _validate_recipe(
        {"name": " flow-1 ", "steps": ["alpha"], "carry_context": "false"},
        Path("flow.json"))
    assert recipe["name"] == "flow-1"
    assert recipe["carry_context"] is False
    assert recipe["steps"] == [{"name": "alpha", "query": ""}]

    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "flow.json").write_text(
        json.dumps({"name": "flow-1", "steps": ["alpha"]}),
        encoding="utf-8")
    registry = ChainRecipeRegistry.from_skills_dir(tmp_path)
    assert [item["name"] for item in registry.list()] == ["flow-1"]


@pytest.mark.parametrize(
    "bad", ["", "   ", "bad name", "bad.name", "x" * 65])
def test_control_string_name_validation_is_unchanged(bad):
    with pytest.raises(SkillError):
        _validate_recipe(recipe_payload(bad), Path("bad.json"))


def test_control_steps_and_boolean_validation_unchanged():
    with pytest.raises(SkillError):
        _validate_recipe({"name": "r", "steps": []}, Path("bad.json"))
    with pytest.raises(SkillError):
        _validate_recipe(
            {"name": "r", "steps": ["a"], "carry_context": "maybe"},
            Path("bad.json"))
