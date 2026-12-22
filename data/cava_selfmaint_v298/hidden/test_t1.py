"""Hidden tests for chat_server GET /v1/learning/adapters malformed active file.

Defect: do_GET parses active_adapter_file with json.loads(...).get("path")
without checking that the JSON value is an object or that the path value is a
string, and catches only OSError/JSONDecodeError.  A valid non-object JSON
document (list, null, number, string, bool) or a non-UTF-8 active file raises
AttributeError/UnicodeDecodeError out of the HTTP GET handler instead of
returning active="" like resolve_adapter does.
"""
from __future__ import annotations

import json

import pytest

from atomzero import chat_server


class _FakeHandler:
    path = "/v1/learning/adapters"

    def __init__(self):
        self.responses = []

    def _json(self, code, payload):
        self.responses.append((code, payload))


def _call_adapters(tmp_path, history_text, active_bytes=None, active_exists=True):
    history = tmp_path / "adapter_history.jsonl"
    if history_text is not None:
        history.write_text(history_text, encoding="utf-8")
    active = tmp_path / "active_adapter.json"
    if active_exists and active_bytes is not None:
        active.write_bytes(active_bytes)
    old = dict(chat_server._state)
    chat_server._state.update({
        "adapter_history_path": str(history),
        "active_adapter_file": str(active),
    })
    handler = _FakeHandler()
    try:
        chat_server.Handler.do_GET(handler)
    finally:
        chat_server._state.clear()
        chat_server._state.update(old)
    assert len(handler.responses) == 1
    code, payload = handler.responses[0]
    assert code == 200
    return payload


HISTORY = json.dumps({
    "version": "v0001",
    "path": "checkpoints/adapters_feedback/v0001",
    "examples": 8,
}) + "\n"


@pytest.mark.parametrize("active_text", [
    '["not", "an", "object"]',
    'null',
    '123',
    '"models/active.pt"',
    'true',
])
def test_non_object_active_json_returns_empty_active(tmp_path, active_text):
    payload = _call_adapters(
        tmp_path, HISTORY, active_text.encode("utf-8"))
    assert payload["active"] == ""
    assert payload["data"] == [json.loads(HISTORY)]


@pytest.mark.parametrize("active_text", [
    '{"path": 123}',
    '{"path": null}',
    '{"path": ["models/active.pt"]}',
    '{"path": true}',
])
def test_non_string_active_path_returns_empty_active(tmp_path, active_text):
    payload = _call_adapters(
        tmp_path, HISTORY, active_text.encode("utf-8"))
    assert payload["active"] == ""
    assert payload["data"] == [json.loads(HISTORY)]


def test_non_utf8_active_file_returns_empty_active(tmp_path):
    payload = _call_adapters(
        tmp_path, HISTORY, b'{"path": "\xff"}')
    assert payload["active"] == ""
    assert payload["data"] == [json.loads(HISTORY)]


def test_corrupt_json_active_file_returns_empty_active(tmp_path):
    payload = _call_adapters(tmp_path, HISTORY, b"{not json")
    assert payload["active"] == ""
    assert payload["data"] == [json.loads(HISTORY)]


def test_control_valid_active_and_history_are_returned(tmp_path):
    active = json.dumps({"path": "models/active.pt"}).encode("utf-8")
    payload = _call_adapters(tmp_path, HISTORY, active)
    assert payload["active"] == "models/active.pt"
    assert payload["data"] == [json.loads(HISTORY)]
    assert payload["history"].endswith("adapter_history.jsonl")
    assert payload["active_file"].endswith("active_adapter.json")


def test_control_missing_active_file_returns_empty_active(tmp_path):
    payload = _call_adapters(
        tmp_path, HISTORY, active_bytes=None, active_exists=False)
    assert payload["active"] == ""
    assert payload["data"] == [json.loads(HISTORY)]


def test_control_invalid_history_lines_are_skipped(tmp_path):
    history = HISTORY + "{not json\n" + json.dumps({"version": "v0002"}) + "\n"
    active = json.dumps({"path": "models/active.pt"}).encode("utf-8")
    payload = _call_adapters(tmp_path, history, active)
    assert payload["active"] == "models/active.pt"
    assert [row["version"] for row in payload["data"]] == ["v0001", "v0002"]
