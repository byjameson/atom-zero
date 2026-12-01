"""Budget guard must leave a reserve for download/destroy time."""

from __future__ import annotations

from scripts.vastai.budget_check import affordable


def test_affordable_accepts_job_with_reserve() -> None:
    verdict = affordable(0.68, 6.0, 9.74, reserve=1.0)
    assert verdict["cost"] == 4.08
    assert verdict["remaining"] == 5.66
    assert verdict["ok"] is True


def test_affordable_rejects_job_that_consumes_reserve() -> None:
    verdict = affordable(0.68, 40.0, 9.74, reserve=1.0)
    assert verdict["remaining"] < 1.0
    assert verdict["ok"] is False
