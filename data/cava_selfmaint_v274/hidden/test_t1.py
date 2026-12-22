"""Self-contained hidden tests for chat_server.Handler._improvement_ledger."""
from __future__ import annotations

import json

import pytest

from atomzero import chat_server


def _load(monkeypatch, tmp_path, payloads):
    path = tmp_path / "improvement_ledger.jsonl"
    path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in payloads),
        encoding="utf-8",
    )
    monkeypatch.setitem(
        chat_server._state, "improvement_ledger_path", str(path))
    return chat_server.Handler._improvement_ledger(None)


@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\u0085"])
def test_ledger_preserves_unicode_line_separator_in_string(
        monkeypatch, tmp_path, separator):
    payload = {"note": f"left{separator}right"}
    returned_path, ledger = _load(monkeypatch, tmp_path, [payload])
    assert returned_path == tmp_path / "improvement_ledger.jsonl"
    assert ledger == [payload]


def test_ledger_preserves_unicode_line_separator_in_key(monkeypatch, tmp_path):
    payload = {"left\u2028right": "value", "nil": None}
    _, ledger = _load(monkeypatch, tmp_path, [payload])
    assert ledger == [payload]


def test_ledger_preserves_nested_unicode_separators(monkeypatch, tmp_path):
    payload = {"note": ["first\u2029second", {"text": "third\u0085fourth"}]}
    _, ledger = _load(monkeypatch, tmp_path, [payload])
    assert ledger == [payload]


def test_control_normal_records_are_read_in_order(monkeypatch, tmp_path):
    payloads = [{"n": 1}, {"n": 2, "note": "plain"}]
    _, ledger = _load(monkeypatch, tmp_path, payloads)
    assert ledger == payloads


def test_control_non_separator_unicode_and_escaped_newline(monkeypatch, tmp_path):
    payload = {"note": "İstanbul \U0001f600 中文", "text": "line1\nline2"}
    _, ledger = _load(monkeypatch, tmp_path, [payload])
    assert ledger == [payload]


def test_control_blank_lines_are_skipped(monkeypatch, tmp_path):
    path = tmp_path / "improvement_ledger.jsonl"
    path.write_text(
        "\n" + json.dumps({"a": 1}) + "\n\n" + json.dumps({"a": 2}) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(
        chat_server._state, "improvement_ledger_path", str(path))
    _, ledger = chat_server.Handler._improvement_ledger(None)
    assert ledger == [{"a": 1}, {"a": 2}]


def test_control_crlf_records_still_parse(monkeypatch, tmp_path):
    path = tmp_path / "improvement_ledger.jsonl"
    path.write_bytes(
        (json.dumps({"a": 1}) + "\r\n" + json.dumps({"a": 2}) + "\r\n").encode("utf-8")
    )
    monkeypatch.setitem(
        chat_server._state, "improvement_ledger_path", str(path))
    _, ledger = chat_server.Handler._improvement_ledger(None)
    assert ledger == [{"a": 1}, {"a": 2}]


def test_control_missing_file_returns_empty_ledger(monkeypatch, tmp_path):
    path = tmp_path / "does_not_exist.jsonl"
    monkeypatch.setitem(
        chat_server._state, "improvement_ledger_path", str(path))
    returned_path, ledger = chat_server.Handler._improvement_ledger(None)
    assert returned_path == path
    assert ledger == []


def test_control_malformed_json_still_raises_json_error(monkeypatch, tmp_path):
    path = tmp_path / "improvement_ledger.jsonl"
    path.write_text("{not json}\n", encoding="utf-8")
    monkeypatch.setitem(
        chat_server._state, "improvement_ledger_path", str(path))
    with pytest.raises(json.JSONDecodeError):
        chat_server.Handler._improvement_ledger(None)
