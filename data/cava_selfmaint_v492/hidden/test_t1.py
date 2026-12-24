"""Hidden audit83 tests: temporal.assess_validity inverted validity window.

Target: atomzero/temporal.py::assess_validity. A hit whose valid_until is
earlier than valid_from is silently classified with contradictory
not_yet/expired statuses and nonsensical day counts instead of raising
ValueError. Inverted windows must raise ValueError; equal bounds and valid
windows keep current behavior.
"""
from __future__ import annotations

import pytest

from atomzero.temporal import assess_validity, filter_as_of


def _hit(valid_from, valid_until):
    hit = {"source": "s", "title": "t"}
    if valid_from is not None:
        hit["valid_from"] = valid_from
    if valid_until is not None:
        hit["valid_until"] = valid_until
    return hit


# ---------------------------------------------------------------- defects

def test_defect_inverted_window_past_as_of_raises():
    hit = _hit("2026-12-31", "2026-01-01")
    with pytest.raises(ValueError):
        assess_validity(hit, "2025-12-01")


def test_defect_inverted_window_inside_as_of_raises():
    hit = _hit("2026-12-31", "2026-01-01")
    with pytest.raises(ValueError):
        assess_validity(hit, "2026-06-01")


def test_defect_inverted_window_future_as_of_raises():
    hit = _hit("2026-12-31", "2026-01-01")
    with pytest.raises(ValueError):
        assess_validity(hit, "2027-01-01")


def test_defect_one_day_inverted_window_raises_with_message():
    hit = _hit("2026-06-15", "2026-06-14")
    with pytest.raises(ValueError) as excinfo:
        assess_validity(hit, "2026-06-15")
    assert "valid" in str(excinfo.value).lower()


def test_defect_filter_as_of_propagates_inverted_window():
    hits = [{"source": "ok", "valid_from": "2026-01-01",
             "valid_until": "2026-12-31"},
            {"source": "bad", "valid_from": "2026-12-31",
             "valid_until": "2026-01-01"}]
    with pytest.raises(ValueError):
        filter_as_of(hits, "2026-06-01")


# ---------------------------------------------------------------- controls

def test_equal_valid_from_and_until_allowed():
    hit = _hit("2026-06-15", "2026-06-15")
    result = assess_validity(hit, "2026-06-15")
    assert result["status"] == "valid"
    assert result["days_remaining"] == 0
    assert result["days_until_start"] == 0


def test_normal_window_inside_valid():
    result = assess_validity(_hit("2026-01-01", "2026-12-31"), "2026-06-01")
    assert result["status"] == "valid"
    assert result["days_remaining"] > 0
    assert result["days_until_start"] < 0


def test_normal_window_before_start_not_yet():
    result = assess_validity(_hit("2026-01-01", "2026-12-31"), "2025-12-01")
    assert result["status"] == "not_yet"
    assert result["days_until_start"] > 0


def test_normal_window_after_end_expired():
    result = assess_validity(_hit("2026-01-01", "2026-12-31"), "2027-01-01")
    assert result["status"] == "expired"
    assert result["days_remaining"] < 0


def test_only_valid_from_and_only_valid_until_controls():
    assert assess_validity(_hit("2026-06-01", None), "2026-06-01")["status"] == "valid"
    assert assess_validity(_hit("2026-06-01", None), "2026-05-01")["status"] == "not_yet"
    assert assess_validity(_hit(None, "2026-06-01"), "2026-06-01")["status"] == "valid"
    assert assess_validity(_hit(None, "2026-06-01"), "2026-07-01")["status"] == "expired"


def test_undated_control_unchanged():
    result = assess_validity(_hit(None, None), "2026-06-01")
    assert result["status"] == "undated"
    assert result["days_remaining"] is None
    assert result["days_until_start"] is None


def test_filter_as_of_normal_hits_unchanged():
    hits = [{"source": "a", "valid_from": "2026-01-01",
             "valid_until": "2026-12-31"},
            {"source": "b", "valid_from": "2026-01-01",
             "valid_until": "2026-03-01"},
            {"source": "c"}]
    report = filter_as_of(hits, "2026-06-01")
    assert [e["source"] for e in report["included"]] == ["a", "c"]
    assert [e["source"] for e in report["excluded"]] == ["b"]
