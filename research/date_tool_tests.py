"""Public, validation and hidden tests for the v26 day-of-week tool.

The model sees public/validation failures during the proposal loop. HIDDEN is
never shown; it is the acceptance test. Weekday names are locale-independent.
"""
from __future__ import annotations

import random
from datetime import date

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday")


def weekday_of(value: str) -> str:
    return WEEKDAYS[date.fromisoformat(value).weekday()]


def _case(value: str) -> dict:
    return {"args": [value], "expected": weekday_of(value)}


PUBLIC = [
    _case("2026-12-13"), _case("2000-01-01"), _case("2024-02-29"),
    _case("1999-12-31"), _case("2100-12-31"), _case("1900-01-01"),
]

VALIDATION = [
    _case("2025-01-01"), _case("2023-03-01"), _case("2016-02-29"),
    _case("2038-01-19"), _case("2027-07-04"), _case("2021-12-25"),
]

rng = random.Random(31)
_lo = date(1900, 1, 1).toordinal()
_hi = date(2100, 12, 31).toordinal()
HIDDEN = [_case(date.fromordinal(rng.randint(_lo, _hi)).isoformat())
          for _ in range(28)]
