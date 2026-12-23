"""Hidden tests for reliability._support_ratio huge-int overflow.

Defect: ``_support_ratio`` computes ``supported + 0.5 * weak`` as a float.
For huge JSON-valid integer counts accepted by ``verify``/``_entry_errors``,
the float conversion raises ``OverflowError`` and ``summarize`` (and the CLI)
crash instead of reporting the ratio/status.
"""
from __future__ import annotations

import pytest

from atomzero.reliability import (
    _status,
    _support_ratio,
    summarize,
    verify,
)


BIG = 10**400


def _entry(*, supported, weak, unsupported, claims, conflicts=0):
    return {
        "version": 1,
        "at": "2026-01-01T00:00:00Z",
        "source_id": "a" * 16,
        "supported": supported,
        "weak": weak,
        "unsupported": unsupported,
        "claims": claims,
        "conflicts": conflicts,
    }


@pytest.mark.parametrize("supported", [BIG, 10**1000])
def test_support_ratio_huge_supported_int_does_not_overflow(supported):
    assert _support_ratio(supported, 0, supported) == pytest.approx(1.0)


def test_support_ratio_huge_weak_int_does_not_overflow():
    assert _support_ratio(0, BIG, BIG) == pytest.approx(0.5)


def test_support_ratio_huge_mixed_counts_do_not_overflow():
    ratio = _support_ratio(2 * BIG, 2 * BIG, 4 * BIG)
    assert ratio == pytest.approx(0.75)


def test_summarize_huge_supported_counts_does_not_overflow():
    ledger = [_entry(supported=BIG, weak=0, unsupported=0, claims=BIG)]
    assert verify(ledger)["ok"] is True
    summary = summarize(ledger)
    assert summary["sources"][0]["support_ratio"] == 1.0
    assert summary["sources"][0]["status"] == "reliable"
    assert summary["totals"]["support_ratio"] == 1.0
    assert summary["status"] == "reliable"


def test_summarize_huge_weak_counts_does_not_overflow():
    ledger = [_entry(supported=0, weak=BIG, unsupported=0, claims=BIG)]
    assert verify(ledger)["ok"] is True
    summary = summarize(ledger)
    assert summary["sources"][0]["support_ratio"] == 0.5
    assert summary["sources"][0]["status"] == "mixed"
    assert summary["totals"]["support_ratio"] == 0.5
    assert summary["status"] == "mixed"


def test_control_normal_ratios_and_status_thresholds_unchanged():
    assert _support_ratio(3, 1, 5) == pytest.approx(0.7)
    assert _support_ratio(2, 0, 4) == pytest.approx(0.5)
    assert _support_ratio(0, 0, 0) == 0.0
    assert _support_ratio(4, 0, 5) == pytest.approx(0.8)
    assert _status(0.75) == "reliable"
    assert _status(0.40) == "mixed"
    assert _status(0.39) == "weak"


def test_control_normal_summarize_unchanged():
    ledger = [
        _entry(supported=3, weak=1, unsupported=1, claims=5),
        _entry(supported=2, weak=0, unsupported=0, claims=2),
    ]
    summary = summarize(ledger)
    assert summary["sources"][0]["observations"] == 2
    assert summary["sources"][0]["support_ratio"] == 0.7857
    assert summary["sources"][0]["status"] == "reliable"
    assert summary["totals"]["support_ratio"] == 0.7857
    assert summary["status"] == "reliable"
