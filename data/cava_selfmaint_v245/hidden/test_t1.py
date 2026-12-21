"""Hidden tests for trend._load_ledger line splitting."""
from __future__ import annotations

import pytest

from atomzero.trend import _load_ledger


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\u0085"])
def test_load_ledger_preserves_unicode_line_separators(tmp_path, sep):
    path = tmp_path / "ledger.jsonl"
    payload = {"note": "left" + sep + "right", "n": 1}
    path.write_text(
        '{"note": "left' + sep + 'right", "n": 1}\n',
        encoding="utf-8")
    assert _load_ledger(path) == [payload]


def test_load_ledger_bom_and_unicode_separator(tmp_path):
    path = tmp_path / "bom.jsonl"
    path.write_bytes(
        b"\xef\xbb\xbf" + '{"note": "a\u2028b"}\n'.encode("utf-8"))
    assert _load_ledger(path) == [{"note": "a\u2028b"}]


def test_control_normal_crlf_and_blank_lines_still_load(tmp_path):
    path = tmp_path / "normal.jsonl"
    path.write_bytes(b'{"a": 1}\r\n\r\n{"b": 2}\n')
    assert _load_ledger(path) == [{"a": 1}, {"b": 2}]
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n  \n", encoding="utf-8")
    assert _load_ledger(empty) == []
    assert _load_ledger(tmp_path / "missing.jsonl") == []


def test_control_invalid_json_and_non_object_rejected(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"a": 1}\nnot-json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _load_ledger(bad)
    bad.write_text('{"a": 1}\n[1, 2]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        _load_ledger(bad)
