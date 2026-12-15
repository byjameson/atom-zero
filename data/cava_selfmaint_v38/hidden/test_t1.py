import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.skills import SkillRegistry

TRIGGERS = ["alpha", "re:be.*"]


def _registry(tmp_path):
    folder = tmp_path / "skills"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps({
        "name": "demo",
        "description": "demo skill",
        "triggers": TRIGGERS,
        "prompt": "answer",
        "system": "be brief",
        "max_chunks": 3,
        "enabled": True,
    }), encoding="utf-8")
    return SkillRegistry.from_dir(folder)


def test_list_triggers_are_independent(tmp_path):
    registry = _registry(tmp_path)
    entry = registry.list()[0]
    entry["triggers"].append("leak")
    assert registry.skills[0]["triggers"] == TRIGGERS


def test_repeated_list_returns_original_values(tmp_path):
    registry = _registry(tmp_path)
    registry.list()[0]["triggers"].append("leak")
    assert registry.list()[0]["triggers"] == TRIGGERS


def test_list_shape_and_fields_preserved(tmp_path):
    registry = _registry(tmp_path)
    listed = registry.list()
    assert listed is not registry.list()
    entry = listed[0]
    assert "_compiled" not in entry
    assert entry["name"] == "demo"
    assert entry["description"] == "demo skill"
    assert entry["triggers"] == TRIGGERS
    assert entry["prompt"] == "answer"
    assert entry["system"] == "be brief"
    assert entry["max_chunks"] == 3
    assert entry["enabled"] is True
    assert entry["use_context"] is True
    assert entry["provider"] is True
    assert entry["path"].endswith("demo.json")
