import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.memory_ledger import MemoryLedger, MemoryLedgerError


def test_read_rejects_a_non_object_line(tmp_path):
    path = tmp_path / "ledger.jsonl"
    path.write_text("123\n", encoding="utf-8")
    with pytest.raises(MemoryLedgerError):
        MemoryLedger(path).read()


def test_read_still_returns_valid_events(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    ledger.append("add", "docs", "note.md")
    events = ledger.read()
    assert len(events) == 1
    assert events[0]["op"] == "add"
    assert events[0]["scope"] == "docs"
