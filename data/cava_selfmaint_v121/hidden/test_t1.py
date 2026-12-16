import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.tool_registry import ToolRegistry, ToolRegistryError

CODE = "def add(a, b):\n    return a + b\n"


def entry(**overrides):
    data = {
        "name": "add_tool",
        "version": 1,
        "description": "add two integers",
        "code": CODE,
        "triggers": ["add"],
        "tests": {"public": [{"args": [1, 2], "expected": 3}]},
        "provenance": {"model": "test", "attempts": 1},
        "status": "accepted",
    }
    data.update(overrides)
    return data


def test_save_without_directory_raises_and_writes_nothing(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    registry = ToolRegistry()
    with pytest.raises(ToolRegistryError, match="no registry directory"):
        registry.save(entry())
    assert list(tmp_path.glob("*.json")) == []
    assert registry.tools == []


def test_save_with_configured_or_explicit_directory_still_works(tmp_path):
    configured = ToolRegistry(directory=str(tmp_path / "configured"))
    path = configured.save(entry())
    assert path.is_file()
    assert path.parent == tmp_path / "configured"

    explicit = ToolRegistry()
    other = explicit.save(
        entry(name="other_tool"), directory=tmp_path / "explicit")
    assert other.is_file()
    assert other.parent == tmp_path / "explicit"
    loaded = json.loads(other.read_text(encoding="utf-8"))
    assert loaded["name"] == "other_tool"
