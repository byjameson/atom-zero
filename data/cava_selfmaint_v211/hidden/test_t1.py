"""Hidden tests for MemoryLedger.read non-positive limit handling."""
from __future__ import annotations

import pytest

from atomzero.memory_ledger import MemoryLedger, MemoryLedgerError


def _v211_ml_seed_ledger(tmp_path, count=2):
    ledger = MemoryLedger(tmp_path / "v211_ledger.jsonl")
    for index in range(count):
        ledger.append(
            "document_forget" if index % 2 == 0 else "session_forget",
            "document" if index % 2 == 0 else "session",
            f"target-{index}")
    return ledger


@pytest.mark.parametrize("limit", [0, -1, -5, -50])
def test_read_nonpositive_limit_returns_empty(tmp_path, limit):
    ledger = _v211_ml_seed_ledger(tmp_path)
    assert ledger.read(limit=limit) == []


@pytest.mark.parametrize("limit", [0, -3])
def test_filtered_read_nonpositive_limit_returns_empty(tmp_path, limit):
    ledger = _v211_ml_seed_ledger(tmp_path)
    assert ledger.read(limit=limit, op="document_forget") == []
    assert ledger.read(limit=limit, scope="session") == []


def test_control_missing_ledger_nonpositive_limit_is_empty(tmp_path):
    ledger = MemoryLedger(tmp_path / "missing.jsonl")
    assert ledger.read(limit=0) == []
    assert ledger.read(limit=-1) == []


def test_control_positive_limits_and_order_unchanged(tmp_path):
    ledger = _v211_ml_seed_ledger(tmp_path, count=5)
    assert [row["target"] for row in ledger.read(limit=1)] == ["target-4"]
    assert [row["target"] for row in ledger.read(limit=3)] == [
        "target-4", "target-3", "target-2"]
    assert [row["target"] for row in ledger.read(limit=99)] == [
        "target-4", "target-3", "target-2", "target-1", "target-0"]
    assert [row["target"] for row in ledger.read()] == [
        "target-4", "target-3", "target-2", "target-1", "target-0"]


def test_control_positive_limit_with_filters_unchanged(tmp_path):
    ledger = _v211_ml_seed_ledger(tmp_path, count=4)
    assert [row["target"] for row in ledger.read(
        limit=1, op="document_forget")] == ["target-2"]
    assert [row["target"] for row in ledger.read(
        limit=2, scope="session")] == ["target-3", "target-1"]


def test_control_nonpositive_limit_still_validates_malformed_line(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text("[1, 2]\n", encoding="utf-8")
    with pytest.raises(MemoryLedgerError, match="JSON object"):
        MemoryLedger(path).read(limit=0)


def test_control_nonpositive_limit_still_rejects_invalid_json(tmp_path):
    path = tmp_path / "bad_json.jsonl"
    path.write_text("not-json\n", encoding="utf-8")
    with pytest.raises(MemoryLedgerError, match="invalid JSON"):
        MemoryLedger(path).read(limit=-1)
