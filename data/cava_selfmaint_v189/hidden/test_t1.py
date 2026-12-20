"""Hidden tests for skills/recipe boolean validation error surfacing."""
import json

import pytest

from atomzero.skills import (
    ChainRecipeRegistry,
    SkillError,
    SkillRegistry,
    _validate_recipe,
    _validate_skill,
    main,
)
from pathlib import Path


def _skill_payload(**overrides):
    data = {
        "name": "bad-bool",
        "triggers": ["bad bool"],
        "prompt": "P: {query}",
        "use_context": True,
        "max_chunks": 3,
        "provider": True,
    }
    data.update(overrides)
    return data


def test_from_dir_invalid_boolean_raises_skill_error(tmp_path):
    (tmp_path / "bad.json").write_text(
        json.dumps(_skill_payload(enabled="maybe")), encoding="utf-8")
    with pytest.raises(SkillError):
        SkillRegistry.from_dir(tmp_path)


def test_from_skills_dir_invalid_recipe_boolean_raises_skill_error(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "bad.json").write_text(json.dumps({
        "name": "bad-recipe",
        "steps": ["a", "b"],
        "carry_context": "sometimes",
    }), encoding="utf-8")
    with pytest.raises(SkillError):
        ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_cli_validate_invalid_boolean_returns_json_error(tmp_path, capsys):
    (tmp_path / "bad.json").write_text(
        json.dumps(_skill_payload(provider="maybe")), encoding="utf-8")
    code = main(["--dir", str(tmp_path), "validate"])
    captured = capsys.readouterr()
    assert code == 1
    payload = json.loads(captured.out)
    assert payload["ok"] is False
    assert "boolean" in payload["error"]
    assert captured.err == ""


def test_valid_booleans_and_direct_validation_still_work(tmp_path):
    (tmp_path / "good.json").write_text(
        json.dumps(_skill_payload(enabled="false", provider="no")),
        encoding="utf-8")
    assert SkillRegistry.from_dir(tmp_path).skills == []
    skill = _validate_skill(
        _skill_payload(enabled="true", use_context="0"),
        Path("good.json"))
    assert skill["enabled"] is True
    assert skill["use_context"] is False
    with pytest.raises(ValueError):
        _validate_skill(_skill_payload(enabled="maybe"), Path("bad.json"))
    with pytest.raises(ValueError):
        _validate_recipe(
            {"name": "r", "steps": ["a"], "carry_context": "maybe"},
            Path("r.json"))
