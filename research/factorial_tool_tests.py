"""Public, validation and hidden tests for the v30 factorial tool.

Hidden cases are >200 and disjoint from holdout24, factorial discovery and the
six-domain training mix, so hidden 28/28 is an independent generalisation check.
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


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _blocked_values() -> set[int]:
    values: set[int] = set()
    for name in ("holdout24.jsonl", "factorial_discovery.jsonl"):
        for row in _rows(ROOT / "data" / "skills_v26" / name):
            match = re.search(r"What is (\d+) factorial", row["prompt"])
            if match:
                values.add(int(match.group(1)))
    return values


def _trained_values() -> set[int]:
    values: set[int] = set()
    path = ROOT / "data" / "tool_adapter_v26_sixdomain" / "train_mix.jsonl"
    for row in _rows(path):
        if row.get("source") != "factorial_tool":
            continue
        prompt = row["messages"][0]["content"]
        match = re.search(r"Example: (\d+) ->", prompt)
        if match:
            values.add(int(match.group(1)))
    return values


BLOCKED = _blocked_values()
TRAINED = _trained_values()

PUBLIC_VALUES = (1, 4, 5, 6, 7, 8)
VALIDATION_VALUES = (24, 26, 30, 40, 45, 48)
USED = set(PUBLIC_VALUES) | set(VALIDATION_VALUES)
assert not (USED & BLOCKED), "public/validation overlap holdout24/discovery"

rng = random.Random(57)
HIDDEN_VALUES: list[int] = []
USED.add(250)
USED.add(300)
while len(HIDDEN_VALUES) < 26:
    n = rng.randint(201, 300)
    if n in USED:
        continue
    USED.add(n)
    HIDDEN_VALUES.append(n)
HIDDEN_VALUES.extend([250, 300])
assert not (set(HIDDEN_VALUES) & (BLOCKED | TRAINED)), \
    "hidden overlaps holdout/discovery/training values"


def _case(n: int) -> dict:
    return {"args": [n], "expected": factorial(n)}


PUBLIC = [_case(n) for n in PUBLIC_VALUES]
VALIDATION = [_case(n) for n in VALIDATION_VALUES]
HIDDEN = [_case(n) for n in HIDDEN_VALUES]
