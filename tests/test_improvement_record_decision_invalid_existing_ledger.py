"""Hidden audit83 tests: improvement.record_decision invalid existing ledger.

Target: atomzero/improvement.py::record_decision. The function checks only
isinstance(ledger, list); existing entries are never validated with
verify_ledger before appending, so a ledger with forbidden content keys or
malformed entries silently grows and becomes invalid. Existing ledgers must
validate cleanly; corrupt ones raise ValueError without mutation.
"""
from __future__ import annotations

import pytest

from atomzero.improvement import (
    record_decision,
    verify_ledger,
)

ACTION = {"action_id": "imp-01-unsupported_claims",
          "kind": "unsupported_claims"}
NOW = "2026-01-01T00:00:00Z"


def _valid_ledger():
    ledger = []
    record_decision(ledger, ACTION, "reject", note="first", now=NOW)
    return ledger


# ---------------------------------------------------------------- defects

def test_defect_forbidden_content_key_raises_without_mutation():
    ledger = [{"text": "leak"}]
    snapshot = [dict(ledger[0])]
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve", now=NOW)
    assert ledger == snapshot


def test_defect_non_dict_entry_raises_without_mutation():
    ledger = ["bad-entry"]
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve", now=NOW)
    assert ledger == ["bad-entry"]


def test_defect_missing_required_fields_raises():
    ledger = [{"version": 1}]
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve", now=NOW)
    assert ledger == [{"version": 1}]


def test_defect_unknown_key_entry_raises():
    entry = _valid_ledger()[0]
    entry["extra"] = "nope"
    ledger = [entry]
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve", now=NOW)
    assert len(ledger) == 1


def test_defect_invalid_decision_or_version_entry_raises():
    bad_decision = _valid_ledger()
    bad_decision[0]["decision"] = "maybe"
    with pytest.raises(ValueError):
        record_decision(bad_decision, ACTION, "approve", now=NOW)
    assert len(bad_decision) == 1

    bad_version = _valid_ledger()
    bad_version[0]["version"] = 2
    with pytest.raises(ValueError):
        record_decision(bad_version, ACTION, "approve", now=NOW)
    assert len(bad_version) == 1


def test_defect_malformed_gate_fields_raise():
    entry = _valid_ledger()[0]
    entry["gate_ok"] = True
    ledger = [entry]
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve", now=NOW)
    assert len(ledger) == 1


# ---------------------------------------------------------------- controls

def test_empty_ledger_appends_valid_record():
    ledger = []
    record = record_decision(ledger, ACTION, "approve", note="ok", now=NOW)
    assert len(ledger) == 1
    assert ledger[0] == record
    assert verify_ledger(ledger)["ok"] is True


def test_valid_non_empty_ledger_appends_and_stays_valid():
    ledger = _valid_ledger()
    before = [dict(entry) for entry in ledger]
    record = record_decision(ledger, ACTION, "defer", note="later", now=NOW)
    assert ledger[:1] == before
    assert ledger[1] == record
    assert verify_ledger(ledger)["ok"] is True


def test_non_list_ledger_error_unchanged():
    for bad in (None, {}, "ledger", 3):
        with pytest.raises(ValueError) as excinfo:
            record_decision(bad, ACTION, "approve", now=NOW)
        assert "ledger must be a list" in str(excinfo.value)


def test_invalid_action_and_decision_errors_unchanged():
    ledger = _valid_ledger()
    with pytest.raises(ValueError):
        record_decision(ledger, "not-a-mapping", "approve", now=NOW)
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "maybe", now=NOW)
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve", note=123, now=NOW)
    assert len(ledger) == 1


def test_extreme_timestamp_raises_without_append():
    ledger = _valid_ledger()
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "approve",
                        now="0001-01-01T00:00:00+14:00")
    assert len(ledger) == 1


def test_note_text_not_stored_and_note_id_stable():
    ledger = []
    record_decision(ledger, ACTION, "approve", note="  secret note  ", now=NOW)
    assert "secret" not in repr(ledger)
    assert ledger[0]["note_id"] == record_decision(
        [], ACTION, "approve", note="secret note", now=NOW)["note_id"]
