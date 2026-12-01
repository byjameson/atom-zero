"""Funding-rate statistics for carry research."""
from __future__ import annotations

import statistics


def summarize_funding(events: list[dict]) -> dict:
    rates = [float(event["rate"]) for event in events]
    if not rates:
        raise ValueError("no funding events")
    mean = statistics.mean(rates)
    return {
        "events": len(rates),
        "mean_rate": round(mean, 8),
        "median_rate": round(statistics.median(rates), 8),
        "stdev_rate": round(statistics.pstdev(rates), 8),
        "min_rate": round(min(rates), 8),
        "max_rate": round(max(rates), 8),
        "positive_share": round(
            sum(1 for rate in rates if rate > 0) / len(rates), 4),
        "cumulative_pct": round(sum(rates) * 100.0, 4),
        "annualized_mean_pct": round(mean * 3 * 365 * 100.0, 4),
    }
