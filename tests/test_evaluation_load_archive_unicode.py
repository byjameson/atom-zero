"""Hidden tests for evaluation.load_archive Unicode JSONL separators."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.evaluation import (
    archive_report,
    load_archive,
    write_archive,
)


def _entry(**extra):
    base = {"version": 1, "gate_id": "a" * 16, "checks": [], "ok": True}
    base.update(extra)
    return base


def _encode_line(item) -> bytes:
    return json.dumps(
        item, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _write_records(path: Path, records, newline: bytes = b"\n") -> None:
    data = newline.join(_encode_line(item) for item in records) + newline
    path.write_bytes(data)


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\u0085"])
def test_load_archive_preserves_unicode_separators_in_values(tmp_path, sep):
    path = tmp_path / "gates.jsonl"
    item = _entry(method=f"left{sep}right")
    _write_records(path, [item])
    assert load_archive(path) == [item]


def test_load_archive_preserves_unicode_separator_in_object_key(tmp_path):
    path = tmp_path / "gates.jsonl"
    item = _entry(**{"left\u2028right": 1})
    _write_records(path, [item])
    assert load_archive(path) == [item]


def test_load_archive_multi_record_with_unicode_and_blank_line(tmp_path):
    path = tmp_path / "gates.jsonl"
    first = _entry(method="one\u2028x")
    second = _entry(method="two\u2029y")
    data = (_encode_line(first) + b"\n\n"
            + _encode_line(second) + b"\n")
    path.write_bytes(data)
    assert load_archive(path) == [first, second]


def test_write_archive_then_load_archive_roundtrips_unicode_method(tmp_path):
    path = tmp_path / "gates.jsonl"
    report = {
        "ok": True,
        "method": "round\u2028trip",
        "checks": [{
            "name": "n", "kind": "pytest", "status": "pass",
            "ok": True, "duration_ms": 1, "target": "t",
        }],
    }
    entry = archive_report(report, now="2026-12-21T00:00:00Z")
    write_archive(path, [entry])
    assert load_archive(path) == [entry]


def test_control_normal_records_and_blank_lines(tmp_path):
    path = tmp_path / "gates.jsonl"
    first = _entry(method="plain-one")
    second = _entry(method="plain-two")
    path.write_bytes(
        _encode_line(first) + b"\n\n" + _encode_line(second) + b"\n")
    assert load_archive(path) == [first, second]


def test_control_crlf_records(tmp_path):
    path = tmp_path / "gates.jsonl"
    first = _entry(method="crlf-one")
    second = _entry(method="crlf-two")
    _write_records(path, [first, second], newline=b"\r\n")
    assert load_archive(path) == [first, second]


def test_control_missing_file_returns_empty_list(tmp_path):
    assert load_archive(tmp_path / "missing.jsonl") == []


def test_control_malformed_json_raises_value_error_with_line(tmp_path):
    path = tmp_path / "gates.jsonl"
    path.write_bytes(_encode_line(_entry(method="ok")) + b"\n{not json\n")
    with pytest.raises(ValueError, match=r":2: invalid JSON"):
        load_archive(path)


def test_control_non_object_line_raises_value_error(tmp_path):
    path = tmp_path / "gates.jsonl"
    path.write_bytes(b"[1, 2]\n")
    with pytest.raises(ValueError, match=r":1: must be a JSON object"):
        load_archive(path)


def test_control_ascii_archive_roundtrip(tmp_path):
    path = tmp_path / "gates.jsonl"
    report = {
        "ok": True,
        "method": "ascii-method",
        "checks": [{
            "name": "n", "kind": "manual", "status": "manual_required",
            "ok": False, "duration_ms": 0, "target": "",
        }],
    }
    entry = archive_report(report, now="2026-12-21T00:00:00Z")
    write_archive(path, [entry])
    assert load_archive(path) == [entry]
