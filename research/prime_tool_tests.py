"""Public, validation and hidden tests for the v31 prime-counting tool.

Hidden cases are drawn from 501-1000, while holdout25, discovery and the
seven-domain training mix only use 0-500, so 28/28 is an independent check.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prime_count(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("non-negative integer required")
    if n < 2:
        return 0
    sieve = bytearray(b"\x01") * (n + 1)
    sieve[0:2] = b"\x00\x00"
    limit = int(n ** 0.5)
    for i in range(2, limit + 1):
        if sieve[i]:
            start = i * i
            sieve[start:n + 1:i] = b"\x00" * (((n - start) // i) + 1)
    return sum(sieve)


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _blocked_values() -> set[int]:
    values: set[int] = set()
    for name in ("holdout25.jsonl", "prime_discovery.jsonl"):
        for row in _rows(ROOT / "data" / "skills_v26" / name):
            match = re.search(r"up to (\d+)", row["prompt"])
            if match:
                values.add(int(match.group(1)))
    return values


def _trained_values() -> set[int]:
    values: set[int] = set()
    path = ROOT / "data" / "tool_adapter_v27_sevendomain" / "train_mix.jsonl"
    for row in _rows(path):
        if row.get("source") != "prime_tool":
            continue
        prompt = row["messages"][0]["content"]
        match = re.search(r"Example: (\d+) ->", prompt)
        if match:
            values.add(int(match.group(1)))
    return values


BLOCKED = _blocked_values()
TRAINED = _trained_values()

PUBLIC_VALUES = (10, 20, 30, 40, 50, 60)
VALIDATION_VALUES = (100, 150, 200, 250, 300, 400)
USED = set(PUBLIC_VALUES) | set(VALIDATION_VALUES)
assert not (USED & BLOCKED), "public/validation overlap holdout25/discovery"

rng = random.Random(60)
HIDDEN_VALUES: list[int] = []
USED.add(997)
USED.add(1000)
while len(HIDDEN_VALUES) < 26:
    n = rng.randint(501, 1000)
    if n in USED:
        continue
    USED.add(n)
    HIDDEN_VALUES.append(n)
HIDDEN_VALUES.extend([997, 1000])
assert not (set(HIDDEN_VALUES) & (BLOCKED | TRAINED)), \
    "hidden overlaps holdout/discovery/training values"


def _case(n: int) -> dict:
    return {"args": [n], "expected": prime_count(n)}


PUBLIC = [_case(n) for n in PUBLIC_VALUES]
VALIDATION = [_case(n) for n in VALIDATION_VALUES]
HIDDEN = [_case(n) for n in HIDDEN_VALUES]
