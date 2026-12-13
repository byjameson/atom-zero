"""Public, validation and hidden tests for the v27 GCD tool."""
from __future__ import annotations

import random


def gcd(a: int, b: int) -> int:
    if isinstance(a, bool) or isinstance(b, bool):
        raise ValueError("integers required")
    if not isinstance(a, int) or not isinstance(b, int) or a <= 0 or b <= 0:
        raise ValueError("positive integers required")
    while b:
        a, b = b, a % b
    return a


def _case(a: int, b: int) -> dict:
    return {"args": [a, b], "expected": gcd(a, b)}


PUBLIC = [_case(*pair) for pair in (
    (12, 18), (84, 132), (17, 5), (100, 75), (270, 192), (1071, 462),
)]

VALIDATION = [_case(*pair) for pair in (
    (48, 180), (56, 98), (101, 103), (1000, 625), (3999, 999),
    (123456, 7890),
)]

rng = random.Random(43)
HIDDEN = [_case(rng.randint(2, 9999), rng.randint(2, 9999))
          for _ in range(28)]
