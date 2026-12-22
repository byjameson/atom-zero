"""Hidden tests for skills.ChainRecipeRegistry.from_skills_dir decode errors.

Defect: the recipe loader catches OSError and json.JSONDecodeError but not
UnicodeDecodeError, so a non-UTF-8 recipe JSON file leaks a raw
UnicodeDecodeError instead of the documented SkillError (the sibling
SkillRegistry.from_dir already wraps decode errors in SkillError).
"""
from __future__ import annotations

import json

import pytest

from atomzero.skills import (
    ChainRecipeRegistry,
    SkillError,
    main,
)


def _write_valid(folder, name="recipe-1"):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    path.write_text(json.dumps({
        "name": name,
        "description": "test recipe",
        "steps": ["first", "second"],
        "carry_context": False,
    }), encoding="utf-8")
    return path


def test_non_utf8_recipe_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_bytes(b"\xff\xfe")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_invalid_utf8_inside_json_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_bytes(
        b'{"name": "\xff", "steps": ["a"]}')
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_utf16_encoded_recipe_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    text = '{"name": "r", "steps": ["a"]}'
    (chains / "utf16.json").write_bytes(
        b"\xff\xfe" + text.encode("utf-16-le"))
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_non_utf8_after_valid_recipe_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    _write_valid(chains, "a-valid")
    (chains / "b-bad.json").write_bytes(b"\x80\x81")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_non_utf8_before_valid_recipe_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    (chains).mkdir()
    (chains / "a-bad.json").write_bytes(b"\x80\x81")
    _write_valid(chains, "b-valid")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_cli_recipes_non_utf8_returns_json_error(tmp_path, capsys):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_bytes(b"\xff\xfe")
    code = main(["--dir", str(tmp_path), "recipes"])
    captured = capsys.readouterr()
    assert code == 1
    payload = json.loads(captured.out)
    assert payload["ok"] is False
    assert payload["error"]


def test_cli_recipe_non_utf8_returns_json_error(tmp_path, capsys):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_bytes(b"\xff\xfe")
    code = main(["--dir", str(tmp_path), "recipe", "bad", "query"])
    captured = capsys.readouterr()
    assert code == 1
    payload = json.loads(captured.out)
    assert payload["ok"] is False
    assert payload["error"]


def test_control_missing_chains_dir_returns_empty_registry(tmp_path):
    registry = ChainRecipeRegistry.from_skills_dir(tmp_path)
    assert registry.list() == []


def test_control_valid_recipe_loads_and_get_returns_copy(tmp_path):
    chains = tmp_path / "chains"
    _write_valid(chains, "flow-1")
    registry = ChainRecipeRegistry.from_skills_dir(tmp_path)
    listed = registry.list()
    assert [item["name"] for item in listed] == ["flow-1"]
    assert listed[0]["steps"] == [
        {"name": "first", "query": ""},
        {"name": "second", "query": ""},
    ]
    assert listed[0]["carry_context"] is False
    recipe = registry.get("flow-1")
    assert recipe["name"] == "flow-1"
    with pytest.raises(SkillError):
        registry.get("missing")


def test_control_duplicate_recipe_name_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    _write_valid(chains, "dup")
    path = chains / "dup-2.json"
    path.write_text(json.dumps({
        "name": "dup", "steps": ["first"],
    }), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_malformed_json_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_invalid_steps_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text(json.dumps({
        "name": "bad", "steps": [],
    }), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_non_object_recipe_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text("[]", encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_non_string_recipe_name_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text(json.dumps({
        "name": 123, "steps": ["first"],
    }), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_control_utf8_bom_recipe_loads(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bom.json").write_text(json.dumps({
        "name": "bom-recipe", "steps": ["first"],
    }), encoding="utf-8-sig")
    registry = ChainRecipeRegistry.from_skills_dir(tmp_path)
    assert [item["name"] for item in registry.list()] == ["bom-recipe"]
