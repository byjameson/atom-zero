"""Hidden tests for growth_report._load_jsonl line splitting."""
from __future__ import annotations

import io

import pytest

from atomzero.growth_report import _load_jsonl


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\u0085"])
def test_load_jsonl_preserves_unicode_line_separators(tmp_path, sep):
    path = tmp_path / "line.jsonl"
    payload = {"note": "left" + sep + "right", "n": 1}
    path.write_text(
        '{"note": "left' + sep + 'right", "n": 1}\n',
        encoding="utf-8")
    assert _load_jsonl(str(path)) == [payload]


def test_load_jsonl_stdin_preserves_bom_and_unicode_separator(monkeypatch):
    monkeypatch.setattr(
        "sys.stdin", io.StringIO('\ufeff{"note": "a\u2028b"}\n'))
    assert _load_jsonl("-") == [{"note": "a\u2028b"}]


def test_control_normal_and_crlf_jsonl_still_load(tmp_path):
    path = tmp_path / "normal.jsonl"
    path.write_bytes(
        b'{"a": 1}\r\n\r\n{"b": 2}\n')
    assert _load_jsonl(str(path)) == [{"a": 1}, {"b": 2}]
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n  \n", encoding="utf-8")
    assert _load_jsonl(str(empty)) == []


def test_control_invalid_json_and_non_object_rejected(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"a": 1}\nnot-json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _load_jsonl(str(bad))
    bad.write_text('{"a": 1}\n[1, 2]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        _load_jsonl(str(bad))
