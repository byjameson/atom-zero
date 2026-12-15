import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.tool_registry import ToolRegistry

CODE = "def run():\n    return 1\n"

ENTRY = {
    "name": "demo",
    "code": CODE,
    "triggers": ["alpha"],
    "tests": {"unit": "ok"},
    "provenance": {"author": "tester"},
}


def _registry(tmp_path):
    folder = tmp_path / "tools"
    folder.mkdir()
    (folder / "demo.json").write_text(json.dumps(ENTRY), encoding="utf-8")
    return ToolRegistry.from_dir(folder)


def test_list_result_has_independent_nested_values(tmp_path):
    registry = _registry(tmp_path)
    entry = registry.list()[0]
    entry["triggers"].append("mutated")
    entry["tests"]["unit"] = "changed"
    entry["provenance"]["author"] = "mutated"
    assert registry.tools[0]["triggers"] == ["alpha"]
    assert registry.tools[0]["tests"] == {"unit": "ok"}
    assert registry.tools[0]["provenance"] == {"author": "tester"}


def test_get_result_has_independent_nested_values(tmp_path):
    registry = _registry(tmp_path)
    item = registry.get("demo")
    assert item is not registry.tools[0]
    item["triggers"].append("mutated")
    item["tests"]["unit"] = "changed"
    assert registry.tools[0]["triggers"] == ["alpha"]
    assert registry.tools[0]["tests"] == {"unit": "ok"}


def test_list_shape_and_fields_preserved(tmp_path):
    registry = _registry(tmp_path)
    listed = registry.list()
    assert listed is not registry.list()
    entry = listed[0]
    assert "path" not in entry
    assert entry["name"] == "demo"
    assert entry["version"] == 1
    assert entry["description"] == ""
    assert entry["code"] == CODE
    assert entry["code_sha256"] == registry.tools[0]["code_sha256"]
    assert entry["triggers"] == ["alpha"]
    assert entry["tests"] == {"unit": "ok"}
    assert entry["provenance"] == {"author": "tester"}
    assert entry["status"] == "accepted"


def test_get_missing_and_save_round_trip(tmp_path):
    registry = _registry(tmp_path)
    assert registry.get("nope") is None
    other = {
        "name": "other",
        "code": "def go():\n    return 2\n",
        "triggers": [],
        "tests": {},
    }
    out = tmp_path / "saved"
    registry.save(other, out)
    names = {item["name"] for item in registry.list()}
    assert names == {"demo", "other"}
    assert registry.get("other")["code"] == other["code"]
