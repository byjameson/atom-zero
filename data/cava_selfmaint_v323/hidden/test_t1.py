"""Hidden tests for MemoryLedger.append non-mapping content bypass.

Defect: before/after/meta are stored as-is when truthy and _contains_content
only inspects mapping keys. Passing a raw string/list/int as before, after or
meta persists arbitrary text in the "content-free" ledger and verify() still
reports ok. The fix rejects non-mapping before/after/meta before writing.
"""
from __future__ import annotations

import pytest

from atomzero.memory_ledger import MemoryLedger, MemoryLedgerError


def test_append_rejects_string_before(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      before="private secret text")
    assert not ledger.path.exists()


def test_append_rejects_string_after(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      after="private answer text")
    assert not ledger.path.exists()


def test_append_rejects_string_meta(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      meta="private note text")
    assert not ledger.path.exists()


def test_append_rejects_list_before(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      before=["secret"])
    assert not ledger.path.exists()


def test_append_rejects_empty_list_after(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt", after=[])
    assert not ledger.path.exists()


def test_append_rejects_empty_list_meta(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt", meta=[])
    assert not ledger.path.exists()


def test_append_rejects_integer_after(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt", after=123)
    assert not ledger.path.exists()


def test_append_rejects_tuple_before(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      before=("secret",))
    assert not ledger.path.exists()


def test_rejected_append_does_not_poison_existing_ledger(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    first = ledger.append("document_forget", "document", "a.txt",
                          before={"chunks": 2})
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "b.txt",
                      meta="private note")
    entries = ledger.read()
    assert [entry["id"] for entry in entries] == [first["id"]]
    assert ledger.verify()["ok"] is True


def test_control_none_defaults_to_empty_mappings(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    event = ledger.append("document_forget", "document", "note.txt",
                          before=None, after=None, meta=None)
    assert event["before"] == {}
    assert event["after"] == {}
    assert event["meta"] == {}
    assert ledger.verify()["ok"] is True


def test_control_valid_mapping_fields_accepted(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    event = ledger.append("document_forget", "document", "note.txt",
                          before={"chunks": 2}, after={"chunks": 0},
                          meta={"count": 2})
    assert event["before"] == {"chunks": 2}
    assert event["after"] == {"chunks": 0}
    assert event["meta"] == {"count": 2}
    assert ledger.read()[0]["before"] == {"chunks": 2}


def test_control_nested_content_key_still_rejected(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      before={"meta": {"answer": "secret"}})
    assert not ledger.path.exists()


def test_control_empty_dicts_accepted(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    event = ledger.append("document_forget", "document", "note.txt",
                          before={}, after={}, meta={})
    assert event["before"] == {}
    assert ledger.verify()["ok"] is True


def test_control_other_append_validation_unchanged(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    with pytest.raises(MemoryLedgerError):
        ledger.append("document_forget", "document", "note.txt",
                      meta={"text": "secret"})
    event = ledger.append("session_forget", "session", "web-1",
                          request_id="r1", status="committed")
    assert event["op"] == "session_forget"
    assert event["scope"] == "session"
    assert event["target"] == "web-1"
    assert ledger.read(op="session_forget")[0]["id"] == event["id"]
