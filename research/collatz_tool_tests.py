"""Public, validation and hidden tests for the v28 Collatz tool."""
from __future__ import annotations

import random


def collatz_steps(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("positive integer required")
    steps = 0
    while n != 1:
        n = 3 * n + 1 if n % 2 else n // 2
        steps += 1
    return steps


def _case(n: int) -> dict:
    return {"args": [n], "expected": collatz_steps(n)}


PUBLIC = [_case(n) for n in (1, 2, 3, 6, 27, 97)]

VALIDATION = [_case(n) for n in (7, 9, 10, 15, 871, 6171)]

rng = random.Random(47)
HIDDEN = [_case(rng.randint(1, 9999)) for _ in range(28)]
