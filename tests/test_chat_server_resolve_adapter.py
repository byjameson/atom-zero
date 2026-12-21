"""Hidden tests for chat_server.resolve_adapter malformed active adapter."""
from __future__ import annotations

import json
from pathlib import Path

from atomzero.chat_server import resolve_adapter


def _write(tmp_path: Path, content: bytes | str) -> Path:
    path = tmp_path / "active_adapter.json"
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def test_resolve_adapter_non_object_json_list_falls_back_to_empty(tmp_path):
    path = _write(tmp_path, b'["not", "an", "object"]')
    assert resolve_adapter("auto", str(path)) == ""


def test_resolve_adapter_null_json_falls_back_to_empty(tmp_path):
    path = _write(tmp_path, "null")
    assert resolve_adapter("auto", str(path)) == ""


def test_resolve_adapter_invalid_utf8_falls_back_to_empty(tmp_path):
    path = _write(tmp_path, b'{"path": "\xff"}')
    assert resolve_adapter("auto", str(path)) == ""


def test_resolve_adapter_null_path_falls_back_to_empty(tmp_path):
    path = _write(tmp_path, '{"path": null}')
    assert resolve_adapter("auto", str(path)) == ""


def test_resolve_adapter_non_string_path_falls_back_to_empty(tmp_path):
    path = _write(tmp_path, '{"path": 123}')
    assert resolve_adapter("auto", str(path)) == ""


def test_control_valid_adapter_path_is_returned_unchanged(tmp_path):
    path = _write(tmp_path, json.dumps({"path": "models/active.pt"}))
    assert resolve_adapter("auto", str(path)) == "models/active.pt"


def test_control_missing_path_key_returns_empty(tmp_path):
    path = _write(tmp_path, "{}")
    assert resolve_adapter("auto", str(path)) == ""


def test_control_missing_and_malformed_file_return_empty(tmp_path):
    missing = tmp_path / "missing.json"
    assert resolve_adapter("auto", str(missing)) == ""
    malformed = _write(tmp_path, "{not json")
    assert resolve_adapter("auto", str(malformed)) == ""


def test_control_explicit_adapter_bypasses_file(tmp_path):
    path = _write(tmp_path, b'["bad"]')
    assert resolve_adapter("explicit-adapter", str(path)) == "explicit-adapter"


def test_control_empty_string_path_returns_empty(tmp_path):
    path = _write(tmp_path, '{"path": ""}')
    assert resolve_adapter("auto", str(path)) == ""
