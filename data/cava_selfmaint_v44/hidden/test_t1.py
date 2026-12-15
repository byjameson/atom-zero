import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.skills import ChainRecipeRegistry, SkillRegistry
from atomzero.tool_registry import ToolRegistry


def _skill_folder(tmp_path):
    folder = tmp_path / "skills"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps({
        "name": "demo", "triggers": ["alpha"], "prompt": "p",
    }), encoding="utf-8")
    return folder


def _tool_folder(tmp_path):
    folder = tmp_path / "tools"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps({
        "name": "demo", "code": "def run():\n    return 1\n",
        "triggers": [], "tests": {},
    }), encoding="utf-8")
    return folder


def test_skill_registry_copies_input_list(tmp_path):
    source = list(SkillRegistry.from_dir(_skill_folder(tmp_path)).skills)
    clone = SkillRegistry(source)
    extra = dict(source[0])
    extra["name"] = "extra"
    source.append(extra)
    source[0]["prompt"] = "MUT"
    assert len(clone.skills) == 1
    assert clone.skills[0]["prompt"] == "p"


def test_chain_recipe_registry_copies_input_list(tmp_path):
    recipe = {"name": "flow", "description": "d",
              "steps": [{"name": "alpha", "query": ""}],
              "carry_context": True, "path": "x"}
    source = [recipe]
    clone = ChainRecipeRegistry(source)
    source.append({"name": "extra"})
    source[0]["carry_context"] = False
    assert len(clone.recipes) == 1
    assert clone.recipes[0]["carry_context"] is True


def test_tool_registry_copies_input_list(tmp_path):
    source = list(ToolRegistry.from_dir(_tool_folder(tmp_path)).tools)
    clone = ToolRegistry(source)
    source.append({"name": "extra"})
    source[0]["triggers"].append("leak")
    assert len(clone.tools) == 1
    assert clone.tools[0]["triggers"] == []


def test_clone_behaviour_preserved(tmp_path):
    source = list(SkillRegistry.from_dir(_skill_folder(tmp_path)).skills)
    clone = SkillRegistry(source)
    assert clone.match("alpha")["name"] == "demo"
    assert clone.list()[0]["name"] == "demo"
