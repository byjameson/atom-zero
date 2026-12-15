import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.skills import SkillRegistry


def _registry(tmp_path):
    folder = tmp_path / "skills"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps({
        "name": "demo",
        "description": "demo skill",
        "triggers": ["alpha"],
        "prompt": "answer",
    }), encoding="utf-8")
    return SkillRegistry.from_dir(folder)


def test_match_result_is_independent(tmp_path):
    registry = _registry(tmp_path)
    match = registry.match("alpha")
    assert match is not registry.skills[0]
    match["prompt"] = "MUT"
    match["triggers"].append("leak")
    assert registry.skills[0]["prompt"] == "answer"
    assert registry.skills[0]["triggers"] == ["alpha"]


def test_match_shape_and_none_preserved(tmp_path):
    registry = _registry(tmp_path)
    match = registry.match("alpha")
    assert match["name"] == "demo"
    assert match["prompt"] == "answer"
    assert isinstance(match["_compiled"], list)
    assert match["_compiled"]
    assert registry.match("nothing-matches-here") is None


def test_match_behaviour_preserved(tmp_path):
    registry = _registry(tmp_path)
    assert registry.match("xx alpha yy")["name"] == "demo"
