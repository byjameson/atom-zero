import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.escalation import decide, record_escalation, summarize_growth


def _event():
    ledger = []
    return record_escalation(
        ledger, decide({"kind": "answer", "confidence": 0.9,
                        "privacy": "public"}, policy={}),
        outcome="success", now=datetime(2026, 1, 1, tzinfo=timezone.utc))


def _ledger(*at_values):
    rows = []
    for at in at_values:
        row = dict(_event())
        row["at"] = at
        rows.append(row)
    return rows


def test_offset_event_does_not_beat_later_utc_instant():
    ledger = _ledger("2026-01-01T10:00:00+02:00",
                     "2026-01-01T09:00:00Z")
    assert summarize_growth(ledger)["last_at"] == "2026-01-01T09:00:00Z"
    ledger = _ledger("2026-01-01T09:00:00Z",
                     "2026-01-01T10:00:00+02:00")
    assert summarize_growth(ledger)["last_at"] == "2026-01-01T09:00:00Z"


def test_later_offset_event_is_reported_in_utc_z_form():
    ledger = _ledger("2026-01-01T09:00:00Z",
                     "2026-01-01T12:00:00+02:00")
    assert summarize_growth(ledger)["last_at"] == "2026-01-01T10:00:00Z"
    ledger = _ledger("2026-01-01T12:00:00Z",
                     "2026-01-01T13:00:00+02:00")
    assert summarize_growth(ledger)["last_at"] == "2026-01-01T12:00:00Z"


def test_canonical_events_keep_existing_last_at():
    ledger = _ledger("2026-01-01T09:00:00Z",
                     "2026-01-01T12:00:00Z")
    summary = summarize_growth(ledger)
    assert summary["last_at"] == "2026-01-01T12:00:00Z"
    assert summary["total"] == 2
