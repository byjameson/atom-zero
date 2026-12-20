from __future__ import annotations

import pytest

from atomzero.memory_ledger import MemoryLedger, MemoryLedgerError

VALID = ('{"id":"m_1","ts":"2026-01-01T00:00:00","op":"add",'
         '"scope":"document","target":"a.txt","status":"committed"}')


@pytest.mark.parametrize("entry", ["[1, 2]", '"text"', "123", "null"])
@pytest.mark.parametrize("filters", [
    {"op": "document_forget"},
    {"scope": "document"},
    {"op": "add", "scope": "document"},
])
def test_read_rejects_non_object_entries_even_with_filters(
        tmp_path, entry, filters):
    path = tmp_path / "ledger.jsonl"
    path.write_text(entry + "\n", encoding="utf-8")
    ledger = MemoryLedger(path)
    with pytest.raises(MemoryLedgerError) as excinfo:
        ledger.read(**filters)
    message = str(excinfo.value)
    assert "ledger entry must be a JSON object" in message
    assert ":1:" in message


def test_read_with_filter_rejects_later_malformed_line(tmp_path):
    path = tmp_path / "ledger.jsonl"
    path.write_text(VALID + "\n[1, 2]\n", encoding="utf-8")
    ledger = MemoryLedger(path)
    with pytest.raises(MemoryLedgerError) as excinfo:
        ledger.read(op="add")
    message = str(excinfo.value)
    assert "ledger entry must be a JSON object" in message
    assert ":2:" in message


def test_control_valid_filtered_read_and_malformed_json(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    first = ledger.append("document_forget", "document", "a.txt")
    second = ledger.append("session_forget", "session", "web-1")
    assert [event["id"] for event in ledger.read(op="document_forget")] == [
        first["id"]]
    assert [event["id"] for event in ledger.read(scope="session")] == [
        second["id"]]
    assert [event["id"] for event in ledger.read()] == [
        second["id"], first["id"]]

    bad = tmp_path / "bad.jsonl"
    bad.write_text("not-json\n", encoding="utf-8")
    with pytest.raises(MemoryLedgerError, match="invalid JSON"):
        MemoryLedger(bad).read(op="add")


def test_control_unfiltered_read_and_verify_still_report_bad_object(tmp_path):
    path = tmp_path / "ledger.jsonl"
    path.write_text("[1, 2]\n", encoding="utf-8")
    ledger = MemoryLedger(path)
    with pytest.raises(MemoryLedgerError, match="JSON object"):
        ledger.read()
    report = ledger.verify()
    assert report["ok"] is False
    assert any("must be a JSON object" in error for error in report["errors"])
