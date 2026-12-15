import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.skills import ChainRecipeRegistry, SkillError

STEPS = [{"name": "alpha", "query": ""}, {"name": "beta", "query": "q"}]


def _registry(tmp_path):
    chains = tmp_path / "chains"
    chains.mkdir()
    (chains / "flow.json").write_text(json.dumps({
        "name": "flow",
        "description": "demo chain",
        "steps": ["alpha", {"name": "beta", "query": "q"}],
        "carry_context": True,
    }), encoding="utf-8")
    return ChainRecipeRegistry.from_skills_dir(tmp_path)


def test_list_steps_are_independent(tmp_path):
    registry = _registry(tmp_path)
    entry = registry.list()[0]
    entry["steps"][0]["name"] = "mutated"
    entry["steps"].append({"name": "extra", "query": ""})
    assert registry.recipes[0]["steps"] == STEPS


def test_get_result_is_independent(tmp_path):
    registry = _registry(tmp_path)
    item = registry.get("flow")
    assert item is not registry.recipes[0]
    item["carry_context"] = False
    item["steps"].append({"name": "extra", "query": ""})
    item["steps"][0]["name"] = "mutated"
    assert registry.recipes[0]["carry_context"] is True
    assert registry.recipes[0]["steps"] == STEPS


def test_list_shape_preserved(tmp_path):
    registry = _registry(tmp_path)
    listed = registry.list()
    assert listed is not registry.list()
    entry = listed[0]
    assert set(entry) == {"name", "description", "steps", "carry_context",
                          "path"}
    assert entry["name"] == "flow"
    assert entry["description"] == "demo chain"
    assert entry["steps"] == STEPS
    assert entry["carry_context"] is True
    assert entry["path"].endswith("flow.json")


def test_get_missing_and_value_preserved(tmp_path):
    registry = _registry(tmp_path)
    assert registry.get("flow") == registry.list()[0]
    assert registry.get("flow")["steps"] == STEPS
    try:
        registry.get("nope")
    except SkillError as exc:
        assert "not found" in str(exc)
    else:
        raise AssertionError("missing recipe must raise")
