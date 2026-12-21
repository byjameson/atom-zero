"""Hidden tests for scoreboard.load_jsonl Unicode line separators."""
from __future__ import annotations

import json

import pytest

from atomzero.scoreboard import load_jsonl, record_run, write_jsonl


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\u0085"])
def test_unicode_separator_inside_json_string_is_preserved(tmp_path, sep):
    path = tmp_path / "scoreboard.jsonl"
    obj = {"label": "left" + sep + "right"}
    path.write_text(json.dumps(obj, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    assert load_jsonl(path) == [obj]


def test_multiple_records_with_unicode_separators_and_blank_line(tmp_path):
    path = tmp_path / "scoreboard.jsonl"
    first = {"label": "a\u2028b"}
    second = {"label": "c\u2029d"}
    path.write_text(
        json.dumps(first, ensure_ascii=False) + "\n\n"
        + json.dumps(second, ensure_ascii=False) + "\n",
        encoding="utf-8")
    assert load_jsonl(path) == [first, second]


def test_unicode_separator_inside_json_key_is_preserved(tmp_path):
    path = tmp_path / "scoreboard.jsonl"
    obj = {"key\u2028part": "value"}
    path.write_text(json.dumps(obj, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    assert load_jsonl(path) == [obj]


def test_control_normal_jsonl_roundtrip(tmp_path):
    runs = []
    record_run(runs, commit="514632e", tests_passed=3, tests_failed=0,
               now="2026-11-23T12:00:00Z")
    path = tmp_path / "scoreboard.jsonl"
    write_jsonl(path, runs)
    assert load_jsonl(path) == runs


def test_control_crlf_and_blank_lines_still_load(tmp_path):
    path = tmp_path / "scoreboard.jsonl"
    first = {"a": 1}
    second = {"b": 2}
    path.write_bytes(
        (json.dumps(first) + "\r\n\r\n" + json.dumps(second) + "\r\n")
        .encode("utf-8"))
    assert load_jsonl(path) == [first, second]


def test_control_missing_file_returns_empty(tmp_path):
    assert load_jsonl(tmp_path / "missing.jsonl") == []


def test_control_malformed_json_and_non_object_still_rejected(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_jsonl(bad)
    scalar = tmp_path / "scalar.jsonl"
    scalar.write_text("123\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        load_jsonl(scalar)
