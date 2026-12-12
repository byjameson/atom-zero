"""Tests for the product routing of accepted v26 code tools."""
from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from atomzero import chat_server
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


def test_invalid_time_is_not_routed():
    for prompt in (
        "What time is 99:99 plus 20 minutes? End with 'Answer: HH:MM'.",
        "What time is 24:00 plus 20 minutes? End with 'Answer: HH:MM'.",
    ):
        assert route_accepted_tool(prompt)["handled"] is False


def test_agent_chat_endpoint_routes_accepted_tool():
    old = dict(chat_server._state)
    chat_server._state.clear()
    chat_server._state.update({
        "safety": None, "name": "test", "params": 0, "config": {},
        "metrics": {"requests": 0},
    })
    server = ThreadingHTTPServer(("127.0.0.1", 0), chat_server.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        body = json.dumps({
            "session_id": "test",
            "message": ("What time is 23:50 plus 20 minutes? "
                        "End with 'Answer: HH:MM'."),
        }).encode("utf-8")
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_port}/v1/agent/chat",
            data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["source"] == "accepted_tool"
        assert payload["reply"] == "Answer: 00:10"
        assert payload["tool_calls"][0]["tool"] == "time_add_minutes"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        chat_server._state.clear()
        chat_server._state.update(old)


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
