"""Public, validation and hidden tests for the v29 Fibonacci tool."""
from __future__ import annotations

import random


def fib(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("non-negative integer required")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _case(n: int) -> dict:
    return {"args": [n], "expected": fib(n)}


PUBLIC = [_case(n) for n in (0, 1, 2, 5, 10, 20)]

VALIDATION = [_case(n) for n in (30, 40, 50, 60, 80, 100)]

rng = random.Random(51)
HIDDEN = [_case(rng.randint(0, 300)) for _ in range(28)]
