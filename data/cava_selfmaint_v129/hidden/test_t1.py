import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.memory_ledger import MemoryLedger


def test_verify_reports_a_non_object_line(tmp_path):
    path = tmp_path / "ledger.jsonl"
    path.write_text("123\n", encoding="utf-8")
    report = MemoryLedger(path).verify()
    assert report["ok"] is False
    assert any("must be a JSON object" in error for error in report["errors"])


def test_verify_still_accepts_a_valid_event(tmp_path):
    ledger = MemoryLedger(tmp_path / "ledger.jsonl")
    ledger.append("add", "docs", "note.md")
    report = ledger.verify()
    assert report == {"ok": True, "path": str(ledger.path), "events": 1,
                      "errors": []}
