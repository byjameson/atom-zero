"""Tests for the product routing of accepted v26 code tools."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.accepted_tools import (
    AcceptedToolError,
    load_tools,
    route_accepted_tool,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "tool_registry"


def test_time_tool_route_is_exact():
    routed = route_accepted_tool(
        "What time is 23:50 plus 20 minutes? End with 'Answer: HH:MM'.")
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 00:10"
    assert routed["kind"] == "time_add_minutes"


def test_unrelated_prompts_are_not_routed():
    for prompt in (
        "What time is it?",
        "What time is 23:50 plus 20 minutes?",
        "What day of the week is 2026-12-13?",
        "Add 20 minutes to 23:50 and explain.",
        "",
    ):
        assert route_accepted_tool(prompt)["handled"] is False


def test_bundled_hashes_match_registry():
    payload = json.loads(
        (ROOT / "src" / "atomzero" / "accepted_tools.json")
        .read_text(encoding="utf-8"))
    registry = {path.stem: json.loads(path.read_text(encoding="utf-8"))
                for path in REGISTRY.glob("*.json")}
    for item in payload["tools"]:
        entry = registry.get(item["name"])
        assert entry is not None, item["name"]
        assert entry["status"] == "accepted"
        assert entry["code"] == item["code"]
        assert entry["code_sha256"] == item["code_sha256"]


def test_tampered_code_is_rejected(tmp_path):
    payload = json.loads(
        (ROOT / "src" / "atomzero" / "accepted_tools.json")
        .read_text(encoding="utf-8"))
    payload["tools"][0]["code"] += "\n# tampered"
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(AcceptedToolError):
        load_tools(path)
