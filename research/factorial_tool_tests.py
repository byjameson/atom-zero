"""Public, validation and hidden tests for the v30 factorial tool.

The sets are disjoint from holdout24 and factorial discovery; hidden is also
disjoint from public/validation.
"""
from __future__ import annotations

import json
import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def factorial(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("non-negative integer required")
    return math.factorial(n)


def _blocked_values() -> set[int]:
    values: set[int] = set()
    for name in ("holdout24.jsonl", "factorial_discovery.jsonl"):
        path = ROOT / "data" / "skills_v26" / name
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            prompt = json.loads(line)["prompt"]
            match = re.search(r"What is (\d+) factorial", prompt)
            if match:
                values.add(int(match.group(1)))
    return values


BLOCKED = _blocked_values()

PUBLIC_VALUES = (1, 4, 5, 6, 7, 8)
VALIDATION_VALUES = (24, 26, 30, 40, 45, 48)
USED = set(PUBLIC_VALUES) | set(VALIDATION_VALUES)
assert not (USED & BLOCKED), "public/validation overlap holdout24/discovery"

rng = random.Random(57)
HIDDEN_VALUES: list[int] = []
while len(HIDDEN_VALUES) < 26:
    n = rng.randint(0, 200)
    if n in BLOCKED or n in USED:
        continue
    USED.add(n)
    HIDDEN_VALUES.append(n)
HIDDEN_VALUES.extend([200, 250])


def _case(n: int) -> dict:
    return {"args": [n], "expected": factorial(n)}


PUBLIC = [_case(n) for n in PUBLIC_VALUES]
VALIDATION = [_case(n) for n in VALIDATION_VALUES]
HIDDEN = [_case(n) for n in HIDDEN_VALUES]
