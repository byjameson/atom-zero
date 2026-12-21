"""Hidden tests for reliability.summarize rounded-ratio/status consistency."""
from __future__ import annotations

import pytest

from atomzero.reliability import add_observation, summarize, verify

NOW = "2026-01-01T00:00:00Z"


def _summary(supported, unsupported):
    ledger = []
    add_observation(
        ledger, "example.org", supported=supported, weak=0,
        unsupported=unsupported, conflicts=0, now=NOW)
    return summarize(ledger)


def test_reported_reliable_boundary_does_not_say_mixed():
    report = _summary(14999, 5001)
    row = report["sources"][0]
    assert row["support_ratio"] == 0.75
    assert row["status"] == "reliable"


def test_reported_mixed_boundary_does_not_say_weak():
    report = _summary(399999, 600001)
    row = report["sources"][0]
    assert row["support_ratio"] == 0.4
    assert row["status"] == "mixed"


def test_totals_reliable_boundary_matches_reported_ratio():
    report = _summary(14999, 5001)
    assert report["totals"]["support_ratio"] == 0.75
    assert report["totals"]["status"] == "reliable"
    assert report["status"] == "reliable"


def test_totals_mixed_boundary_matches_reported_ratio():
    report = _summary(399999, 600001)
    assert report["totals"]["support_ratio"] == 0.4
    assert report["totals"]["status"] == "mixed"
    assert report["status"] == "mixed"


def test_control_exact_thresholds_and_weighted_weak_unchanged():
    for supported, unsupported, ratio, status in (
            (3, 1, 0.75, "reliable"),
            (2, 3, 0.4, "mixed"),
            (1, 2, 0.3333, "weak")):
        report = _summary(supported, unsupported)
        row = report["sources"][0]
        assert row["support_ratio"] == ratio
        assert row["status"] == status
        assert report["totals"]["status"] == status
    ledger = []
    add_observation(
        ledger, "half.example", supported=1, weak=1, unsupported=0,
        conflicts=0, now=NOW)
    row = summarize(ledger)["sources"][0]
    assert row["support_ratio"] == 0.75
    assert row["status"] == "reliable"


def test_control_min_observations_filter_and_totals_unchanged():
    ledger = []
    add_observation(ledger, "twice", supported=1, weak=0, unsupported=1,
                    conflicts=0, now=NOW)
    add_observation(ledger, "twice", supported=2, weak=0, unsupported=0,
                    conflicts=0, now=NOW)
    add_observation(ledger, "once", supported=1, weak=0, unsupported=0,
                    conflicts=0, now=NOW)
    report = summarize(ledger, min_observations=2)
    assert len(report["sources"]) == 1
    assert report["sources"][0]["observations"] == 2
    assert report["totals"]["claims"] == 4
    assert report["totals"]["support_ratio"] == 0.75
    assert report["totals"]["status"] == "reliable"
    assert verify(ledger) == {"ok": True, "entries": 3, "errors": []}


def test_control_invalid_inputs_still_rejected():
    with pytest.raises(ValueError):
        summarize("not-a-list")
    for bad in (-1, 1.5, True, "2"):
        with pytest.raises(ValueError):
            summarize([], min_observations=bad)
