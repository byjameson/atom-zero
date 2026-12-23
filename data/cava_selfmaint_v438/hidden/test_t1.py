"""Hidden audit69 tests: improvement._gate_fields method type validation.

Target: atomzero/improvement.py::_gate_fields(). It coerces gate["method"]
with str(...), so truthy non-string values (int, bool, list, dict) are
accepted and written as gate_method strings into decision records even though
the ledger contract requires a non-empty string method. Non-string methods
must raise ValueError before any ledger append; valid methods and existing
gate validations stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from atomzero.improvement import (
    _gate_fields,
    record_gated_decision,
    verify_ledger,
)

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
ACTION = {"action_id": "imp-01-unsupported_claims",
          "kind": "unsupported_claims"}


def _gate(method="allowlisted_evaluation_gate_v1", ok=True,
          total=2, passed=2, failed=0):
    return {"ok": ok, "summary": {"total": total, "passed": passed,
                                  "failed": failed}, "method": method}


# ---------------------------------------------------------------- defects

def test_defect_integer_method_rejected():
    with pytest.raises(ValueError):
        _gate_fields(_gate(method=123))


def test_defect_bool_true_method_rejected():
    with pytest.raises(ValueError):
        _gate_fields(_gate(method=True))


def test_defect_list_method_rejected():
    with pytest.raises(ValueError):
        _gate_fields(_gate(method=["gate"]))


def test_defect_dict_method_rejected():
    with pytest.raises(ValueError):
        _gate_fields(_gate(method={"name": "gate"}))


def test_defect_float_method_rejected():
    with pytest.raises(ValueError):
        _gate_fields(_gate(method=3.14))


def test_defect_gated_reject_with_int_method_does_not_append():
    ledger = []
    with pytest.raises(ValueError):
        record_gated_decision(
            ledger, ACTION, "reject", _gate(method=123, ok=False,
                                            passed=1, failed=1), now=NOW)
    assert ledger == []


def test_defect_gated_approve_with_list_method_does_not_append():
    ledger = []
    with pytest.raises(ValueError):
        record_gated_decision(
            ledger, ACTION, "approve", _gate(method=["gate"]), now=NOW)
    assert ledger == []


def test_defect_gated_reject_with_bool_method_does_not_append():
    ledger = []
    with pytest.raises(ValueError):
        record_gated_decision(
            ledger, ACTION, "reject", _gate(method=True, ok=False,
                                            passed=1, failed=1), now=NOW)
    assert ledger == []


# ---------------------------------------------------------------- controls

def test_control_valid_method_records_and_verifies():
    ledger = []
    record = record_gated_decision(
        ledger, ACTION, "approve", _gate(), now=NOW)
    assert record["gate_method"] == "allowlisted_evaluation_gate_v1"
    assert verify_ledger(ledger)["ok"] is True


def test_control_method_is_stripped_and_truncated_to_80():
    fields = _gate_fields(_gate(method="  " + "x" * 100 + "  "))
    assert fields["gate_method"] == "x" * 80


def test_control_missing_none_empty_whitespace_method_rejected():
    for method in (None, "", "   "):
        with pytest.raises(ValueError, match="gate.method is required"):
            _gate_fields(_gate(method=method))
    gate = _gate()
    gate.pop("method")
    with pytest.raises(ValueError, match="gate.method is required"):
        _gate_fields(gate)


def test_control_false_method_rejected_and_failed_reject_allowed():
    with pytest.raises(ValueError, match="gate.method is required"):
        _gate_fields(_gate(method=False))
    ledger = []
    record = record_gated_decision(
        ledger, ACTION, "reject", _gate(ok=False, passed=1, failed=1),
        now=NOW)
    assert record["gate_ok"] is False
    assert verify_ledger(ledger)["ok"] is True


def test_control_existing_gate_summary_validations_unchanged():
    with pytest.raises(ValueError):
        _gate_fields(_gate(total=2, passed=1, failed=0))
    with pytest.raises(ValueError, match="gate.ok must be a boolean"):
        _gate_fields({"ok": 1, "summary": {"total": 1, "passed": 1,
                                           "failed": 0}, "method": "m"})
    with pytest.raises(ValueError, match="passing evaluation gate"):
        record_gated_decision(
            [], ACTION, "approve", _gate(ok=False, passed=1, failed=1),
            now=NOW)
