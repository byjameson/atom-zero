"""Hidden tests for adapter_candidates.load_examples separator handling."""
from __future__ import annotations

import io
import json
import sys

import pytest

from atomzero.adapter_candidates import load_examples


def _row(user, assistant="a"):
    return json.dumps(
        {"user": user, "assistant": assistant}, ensure_ascii=False)


def _write(tmp_path, text):
    path = tmp_path / "examples.jsonl"
    path.write_text(text, encoding="utf-8")
    return path


def test_u2028_in_value_is_preserved(tmp_path):
    path = _write(tmp_path, _row("left\u2028right") + "\n")
    rows = load_examples(path)
    assert rows == [{"user": "left\u2028right", "assistant": "a"}]


def test_u2029_in_value_is_preserved(tmp_path):
    path = _write(tmp_path, _row("left\u2029right") + "\n")
    rows = load_examples(path)
    assert rows == [{"user": "left\u2029right", "assistant": "a"}]


def test_u0085_in_value_is_preserved(tmp_path):
    path = _write(tmp_path, _row("left\u0085right") + "\n")
    rows = load_examples(path)
    assert rows == [{"user": "left\u0085right", "assistant": "a"}]


def test_u2028_in_key_is_preserved(tmp_path):
    path = _write(
        tmp_path,
        json.dumps({"left\u2028right": 1}, ensure_ascii=False) + "\n")
    assert load_examples(path) == [{"left\u2028right": 1}]


def test_multiple_records_with_separators_and_blank_line(tmp_path):
    path = _write(
        tmp_path,
        _row("one\u2028x") + "\n\n" + _row("two\u2029y") + "\n")
    rows = load_examples(path)
    assert [row["user"] for row in rows] == [
        "one\u2028x", "two\u2029y"]


def test_stdin_jsonl_with_u2028_is_preserved(monkeypatch):
    raw = _row("stream\u2028user") + "\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(raw))
    rows = load_examples("-")
    assert rows == [{"user": "stream\u2028user", "assistant": "a"}]


def test_control_valid_crlf_and_blank_lines(tmp_path):
    path = _write(
        tmp_path,
        "\n" + _row("alpha", "one") + "\r\n  \r\n"
        + _row("beta", "two") + "\r\n")
    rows = load_examples(path)
    assert rows == [
        {"user": "alpha", "assistant": "one"},
        {"user": "beta", "assistant": "two"},
    ]


def test_control_no_trailing_newline(tmp_path):
    path = _write(tmp_path, _row("alpha", "one"))
    assert load_examples(path) == [{"user": "alpha", "assistant": "one"}]


def test_control_empty_file_returns_empty_list(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")
    assert load_examples(path) == []


def test_control_escaped_ascii_u2028_still_loads(tmp_path):
    path = _write(
        tmp_path,
        json.dumps({"user": "left\u2028right", "assistant": "a"}) + "\n")
    assert load_examples(path) == [
        {"user": "left\u2028right", "assistant": "a"}]


def test_control_malformed_json_is_rejected(tmp_path):
    path = _write(tmp_path, '{"user": \n')
    with pytest.raises(ValueError, match="invalid JSON"):
        load_examples(path)


def test_control_non_object_entry_is_rejected(tmp_path):
    path = _write(tmp_path, "[1, 2]\n")
    with pytest.raises(ValueError, match="must be a JSON object"):
        load_examples(path)
