"""Public, validation and hidden tests for the v29 Fibonacci tool.

The three sets are disjoint from holdout23 and Fibonacci discovery; the hidden
set is also disjoint from public/validation, so fresh-holdout reuse is not
tested on rows the loop already saw.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fib(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("non-negative integer required")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _blocked_values() -> set[int]:
    values: set[int] = set()
    for name in ("holdout23.jsonl", "fibonacci_discovery.jsonl"):
        path = ROOT / "data" / "skills_v26" / name
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            prompt = json.loads(line)["prompt"]
            match = re.search(r"What is F\((\d+)\)", prompt)
            if match:
                values.add(int(match.group(1)))
    return values


BLOCKED = _blocked_values()

PUBLIC_VALUES = (0, 1, 4, 7, 10, 12)
VALIDATION_VALUES = (30, 32, 40, 52, 56, 64)
USED = set(PUBLIC_VALUES) | set(VALIDATION_VALUES)
assert not (USED & BLOCKED), "public/validation overlap holdout23/discovery"
assert len(USED) == 12

rng = random.Random(53)
HIDDEN_VALUES: list[int] = []
while len(HIDDEN_VALUES) < 27:
    n = rng.randint(0, 300)
    if n in BLOCKED or n in USED:
        continue
    USED.add(n)
    HIDDEN_VALUES.append(n)
# The public route accepts unbounded n; make sure a >300 value is exercised.
HIDDEN_VALUES.append(350)


def _case(n: int) -> dict:
    return {"args": [n], "expected": fib(n)}


PUBLIC = [_case(n) for n in PUBLIC_VALUES]
VALIDATION = [_case(n) for n in VALIDATION_VALUES]
HIDDEN = [_case(n) for n in HIDDEN_VALUES]
