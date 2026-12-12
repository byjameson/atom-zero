"""Public, validation and hidden tests for the v26 time tool.

The model sees public/validation failures during the proposal loop. HIDDEN is
never shown; it is the acceptance test.
"""
from __future__ import annotations

import random


def add_minutes(hhmm: str, minutes: int) -> str:
    hours, mins = (int(part) for part in hhmm.split(":"))
    total = (hours * 60 + mins + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def _case(hhmm: str, minutes: int) -> dict:
    return {"args": [hhmm, minutes],
            "expected": add_minutes(hhmm, minutes)}


PUBLIC = [
    _case("09:15", 40), _case("23:50", 20), _case("00:05", 5),
    _case("12:00", 0), _case("22:45", 180), _case("23:59", 1),
]

VALIDATION = [
    _case("01:30", 60), _case("11:45", 90), _case("18:20", 300),
    _case("00:00", 1), _case("13:05", 55), _case("20:10", 150),
]

rng = random.Random(26)
HIDDEN = [_case(f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}",
                rng.randint(0, 300)) for _ in range(28)]
