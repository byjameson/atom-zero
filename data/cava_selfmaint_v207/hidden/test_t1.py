"""Hidden tests for improvement.verify_ledger strict integer version."""
from __future__ import annotations

import copy

import pytest

from atomzero.improvement import summarize_ledger, verify_ledger

BASE = {
    "version": 1,
    "at": "2026-01-01T00:00:00Z",
    "action_id": "action-1",
    "kind": "unsupported_claims",
    "decision": "defer",
    "note_id": "",
}


def test_verify_ledger_rejects_float_version_one():
    entry = dict(BASE, version=1.0)
    report = verify_ledger([entry])
    assert report["ok"] is False
    assert report["entries"] == 1
    assert any("version" in error for error in report["errors"])


def test_summarize_ledger_rejects_float_version_one():
    entry = dict(BASE, version=1.0)
    with pytest.raises(ValueError):
        summarize_ledger([entry])


@pytest.mark.parametrize("bad", [1.0, 1.5, True, False, "1", 2, None])
def test_verify_ledger_rejects_non_integer_or_wrong_versions(bad):
    entry = dict(BASE, version=bad)
    report = verify_ledger([entry])
    assert report["ok"] is False
    assert any("version" in error for error in report["errors"])


def test_control_integer_version_one_remains_valid():
    report = verify_ledger([dict(BASE)])
    assert report == {"ok": True, "entries": 1, "errors": []}
    summary = summarize_ledger([dict(BASE)])
    assert summary["total"] == 1


def test_control_gate_fields_and_other_validation_are_unchanged():
    gated = dict(
        BASE, decision="approve", gate_ok=True, gate_total=2,
        gate_passed=2, gate_method="allowlisted_evaluation_gate_v1")
    assert verify_ledger([gated])["ok"] is True
    bad = copy.deepcopy(gated)
    bad["gate_passed"] = 1
    assert verify_ledger([bad])["ok"] is False
    bad = copy.deepcopy(gated)
    bad["version"] = 1.0
    assert verify_ledger([bad])["ok"] is False
