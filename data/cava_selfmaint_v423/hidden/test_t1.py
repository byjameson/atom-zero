"""Hidden audit65 tests: audit.summarize_results counts error results as passed.

Target: atomzero/audit.py::summarize_results(). passed counts any result whose
ok is True, even when the result also carries an "error" key, producing
contradictory summary (errors=1, passed=1, failed=0, ok=True). Results with an
error must not count as passed; normal counts and empty-list behavior stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.audit import summarize_results


# ---------------------------------------------------------------- defects

def test_defect_ok_true_with_error_not_counted_passed():
    assert summarize_results([{"ok": True, "error": "boom"}]) == {
        "total": 1, "passed": 0, "failed": 1, "errors": 1, "ok": False}


def test_defect_multiple_error_results_not_passed():
    result = summarize_results([
        {"ok": True, "error": "e1"},
        {"ok": True, "error": "e2"},
    ])
    assert result == {
        "total": 2, "passed": 0, "failed": 2, "errors": 2, "ok": False}


def test_defect_mixed_normal_and_error_result():
    result = summarize_results([
        {"ok": True},
        {"ok": True, "error": "x"},
        {"ok": False},
    ])
    assert result == {
        "total": 3, "passed": 1, "failed": 2, "errors": 1, "ok": False}


def test_defect_empty_error_string_still_an_error():
    assert summarize_results([{"ok": True, "error": ""}]) == {
        "total": 1, "passed": 0, "failed": 1, "errors": 1, "ok": False}


def test_defect_none_error_value_still_an_error():
    assert summarize_results([{"ok": True, "error": None}]) == {
        "total": 1, "passed": 0, "failed": 1, "errors": 1, "ok": False}


# ---------------------------------------------------------------- controls

def test_control_existing_mixed_counts_unchanged():
    summary = summarize_results([
        {"ok": True},
        {"ok": False, "error": "bad spec"},
        {"ok": False},
    ])
    assert summary == {
        "total": 3, "passed": 1, "failed": 2, "errors": 1, "ok": False}


def test_control_empty_results_unchanged():
    assert summarize_results([]) == {
        "total": 0, "passed": 0, "failed": 0, "errors": 0, "ok": False}


def test_control_all_passed_unchanged():
    assert summarize_results([{"ok": True}, {"ok": True}]) == {
        "total": 2, "passed": 2, "failed": 0, "errors": 0, "ok": True}


def test_control_failed_with_error_unchanged():
    assert summarize_results([{"ok": False, "error": "x"}]) == {
        "total": 1, "passed": 0, "failed": 1, "errors": 1, "ok": False}


def test_control_failed_without_error_unchanged():
    assert summarize_results([{"ok": False}]) == {
        "total": 1, "passed": 0, "failed": 1, "errors": 0, "ok": False}


def test_control_missing_ok_not_passed():
    assert summarize_results([{}, {"ok": "yes"}]) == {
        "total": 2, "passed": 0, "failed": 2, "errors": 0, "ok": False}
