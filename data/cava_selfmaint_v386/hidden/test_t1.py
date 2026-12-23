"""Hidden tests for evaluation.verify_archive gate_id format validation.

Defect: verify_archive only checks that gate_id is a 16-character string, so
any 16 characters such as "zzzzzzzzzzzzzzzz" or uppercase letters are accepted.
archive_report emits the first 16 lowercase hex characters of a SHA-256 digest,
so verify_archive must enforce the same 16-character lowercase hexadecimal
format.
"""
from __future__ import annotations

import pytest

from atomzero.evaluation import archive_report, verify_archive


def _entry(gate_id="0123456789abcdef"):
    return {
        "version": 1,
        "gate_id": gate_id,
        "checks": [],
        "ok": True,
    }


def test_non_hex_gate_id_is_rejected():
    result = verify_archive([_entry("zzzzzzzzzzzzzzzz")])
    assert result["ok"] is False
    assert result["errors"] == ["entry 0: invalid gate_id"]


def test_gate_id_with_symbols_is_rejected():
    result = verify_archive([_entry("0123456789abcde-")])
    assert result["ok"] is False
    assert any("invalid gate_id" in error for error in result["errors"])


def test_uppercase_hex_gate_id_is_rejected():
    result = verify_archive([_entry("ABCDEF0123456789")])
    assert result["ok"] is False
    assert any("invalid gate_id" in error for error in result["errors"])


def test_control_archive_report_gate_id_is_accepted():
    entry = archive_report({
        "ok": True,
        "method": "m",
        "checks": [{"name": "c", "kind": "manual", "status": "manual_required",
                    "ok": False, "duration_ms": 0}],
    })
    assert len(entry["gate_id"]) == 16
    assert verify_archive([entry]) == {
        "ok": True, "entries": 1, "errors": []}


def test_control_lowercase_hex_gate_ids_are_accepted():
    for value in ("0123456789abcdef", "a" * 16, "0000000000000000",
                  "ffffffffffffffff"):
        assert verify_archive([_entry(value)])["ok"] is True


def test_control_wrong_length_hex_gate_ids_are_rejected():
    for value in ("a" * 15, "a" * 17, "", "0123456789abcde"):
        result = verify_archive([_entry(value)])
        assert result["ok"] is False
        assert any("invalid gate_id" in error for error in result["errors"])


@pytest.mark.parametrize("bad", [None, 1234567890123456, ["a" * 16], b"a" * 16])
def test_control_non_string_gate_ids_are_rejected(bad):
    result = verify_archive([_entry(bad)])
    assert result["ok"] is False
    assert any("invalid gate_id" in error for error in result["errors"])


def test_bad_gate_id_is_reported_alongside_valid_entries():
    result = verify_archive([_entry(), _entry("not-a-valid-gid!")])
    assert result["ok"] is False
    assert result["entries"] == 2
    assert result["errors"] == ["entry 1: invalid gate_id"]
