"""Hidden tests for evaluation.archive_report boolean ok validation."""
from __future__ import annotations

import pytest

from atomzero.evaluation import archive_report


def _v223_report(*, ok=True, check_ok=True, include_check_ok=True):
    check = {"name": "a", "kind": "pytest", "status": "pass",
             "duration_ms": 1}
    if include_check_ok:
        check["ok"] = check_ok
    return {
        "ok": ok,
        "summary": {"total": 1, "passed": 1, "failed": 0},
        "method": "gate",
        "checks": [check],
    }


@pytest.mark.parametrize("bad_ok", ["false", "true", 1, 0, None])
def test_archive_report_rejects_non_boolean_report_ok(bad_ok):
    with pytest.raises(ValueError):
        archive_report(_v223_report(ok=bad_ok), now="2026-11-23T12:00:00Z")


@pytest.mark.parametrize("bad_ok", ["false", 1, 0, None])
def test_archive_report_rejects_non_boolean_check_ok(bad_ok):
    with pytest.raises(ValueError):
        archive_report(
            _v223_report(check_ok=bad_ok), now="2026-11-23T12:00:00Z")


def test_control_valid_boolean_report_and_checks_unchanged():
    entry = archive_report(_v223_report(ok=False, check_ok=False),
                           now="2026-11-23T12:00:00Z")
    assert entry["ok"] is False
    assert entry["checks"][0]["ok"] is False
    assert entry["total"] == 1
    assert entry["passed"] == 1 and entry["failed"] == 0
    assert entry["at"] == "2026-11-23T12:00:00Z"


def test_control_missing_ok_fields_default_to_false():
    report = {
        "method": "gate",
        "checks": [{"name": "a", "kind": "manual", "status": "pass"}],
    }
    entry = archive_report(report, now="2026-11-23T12:00:00Z")
    assert entry["ok"] is False
    assert entry["checks"][0]["ok"] is False


def test_control_counts_still_derived_from_checks():
    entry = archive_report({
        "ok": True,
        "method": "m",
        "checks": [{"name": "a", "ok": True}, {"name": "b", "ok": False}],
    }, now="2026-11-23T12:00:00Z")
    assert (entry["total"], entry["passed"], entry["failed"]) == (2, 1, 1)


def test_control_private_output_fields_are_stripped():
    entry = archive_report({
        "ok": True,
        "method": "m",
        "checks": [{"name": "a", "ok": True, "status": "pass",
                    "output": "private test output"}],
    }, now="2026-11-23T12:00:00Z")
    assert "private test output" not in str(entry)
    assert set(entry["checks"][0]) == {
        "name", "kind", "status", "ok", "duration_ms"}
