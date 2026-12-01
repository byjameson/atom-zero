"""Funding statistics tests."""
from __future__ import annotations

import pytest

from quantbot.funding import summarize_funding


def test_funding_summary() -> None:
    events = [{"rate": 0.0001}, {"rate": 0.0001}, {"rate": -0.0001}]
    report = summarize_funding(events)
    assert report["events"] == 3
    assert report["mean_rate"] == pytest.approx(0.00003333, abs=1e-8)
    assert report["positive_share"] == pytest.approx(0.6667)
    assert report["cumulative_pct"] == pytest.approx(0.01)
    assert report["annualized_mean_pct"] > 0


def test_empty_funding() -> None:
    with pytest.raises(ValueError):
        summarize_funding([])
