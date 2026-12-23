"""Hidden tests for growth_report._load_json strict UTF-8 decoding.

Defect: ``_load_json`` reads files with ``errors="replace"``, silently
turning invalid UTF-8 bytes into U+FFFD and accepting corrupted input; the
CLI consequently returns 1 (or 0) instead of the input-error exit code 2.
"""
from __future__ import annotations

import io
import json

import pytest

from atomzero.growth_report import _load_json, main


def test_load_json_rejects_invalid_utf8_bytes(tmp_path):
    path = tmp_path / "bad.json"
    path.write_bytes(b'{"note": "bad\xffbyte"}')
    with pytest.raises(ValueError):
        _load_json(str(path))


def test_load_json_rejects_truncated_utf8_sequence(tmp_path):
    path = tmp_path / "truncated.json"
    path.write_bytes(b'{"note": "\xe2\x82"}')
    with pytest.raises(ValueError):
        _load_json(str(path))


def test_load_json_rejects_utf8_encoded_surrogate(tmp_path):
    path = tmp_path / "surrogate.json"
    path.write_bytes(b'{"note": "\xed\xa0\x80"}')
    with pytest.raises(ValueError):
        _load_json(str(path))


def test_cli_returns_two_for_invalid_utf8_input(tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_bytes(
        b'{"ok": true, "summary": {"resolved": 1}, "note": "bad\xffbyte"}')
    code = main(["--self-code-diff-json", str(path)])
    captured = capsys.readouterr()
    assert code == 2
    assert "input error" in captured.err


def test_control_valid_utf8_and_bom_load(tmp_path):
    plain = tmp_path / "plain.json"
    plain.write_text('{"note": "caf\u00e9", "ok": true}', encoding="utf-8")
    assert _load_json(str(plain)) == {"note": "caf\u00e9", "ok": True}
    bom = tmp_path / "bom.json"
    bom.write_bytes(
        "\ufeff".encode("utf-8") + b'{"ok": true}')
    assert _load_json(str(bom)) == {"ok": True}


def test_control_invalid_json_and_non_object_still_value_error(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        _load_json(str(bad))
    array = tmp_path / "array.json"
    array.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        _load_json(str(array))


def test_control_stdin_bom_still_loads(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO('\ufeff{"ok": true}'))
    assert _load_json("-") == {"ok": True}


def test_control_cli_valid_file_still_returns_report_code(tmp_path, capsys):
    path = tmp_path / "valid.json"
    path.write_text(json.dumps({"ok": True, "summary": {"resolved": 1}}),
                    encoding="utf-8")
    code = main(["--self-code-diff-json", str(path)])
    capsys.readouterr()
    assert code == 1
