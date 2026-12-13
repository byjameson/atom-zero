"""Public, validation and hidden tests for the v32 modular-exponentiation tool.

Hidden triples use a large range (base 101-999, exponent 1000-5000,
modulus 1000-99991) plus two explicit base-0 edge cases, and are disjoint from
holdout26, discovery, public, validation and the eight-domain training mix.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_PROMPT_RE = re.compile(
    r"What is (\d+)\^(\d+) mod (\d+)\?")


def mod_pow(base: int, exponent: int, modulus: int) -> int:
    if isinstance(base, bool) or not isinstance(base, int) or base < 0:
        raise ValueError("non-negative integer base required")
    if isinstance(exponent, bool) or not isinstance(exponent, int) \
            or exponent < 0:
        raise ValueError("non-negative integer exponent required")
    if isinstance(modulus, bool) or not isinstance(modulus, int) \
            or modulus < 1:
        raise ValueError("positive integer modulus required")
    return pow(base, exponent, modulus)


def _rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _triples(path: Path) -> set[tuple[int, int, int]]:
    values: set[tuple[int, int, int]] = set()
    for row in _rows(path):
        match = _PROMPT_RE.search(row.get("prompt", ""))
        if match:
            values.add(tuple(int(part) for part in match.groups()))
    return values


def _trained_triples() -> set[tuple[int, int, int]]:
    path = ROOT / "data" / "tool_adapter_v28_eightdomain" / "train_mix.jsonl"
    values: set[tuple[int, int, int]] = set()
    for row in _rows(path):
        if row.get("source") != "modpow_tool":
            continue
        match = re.search(r"Example: (\d+)\^(\d+) mod (\d+) ->",
                          row["messages"][0]["content"])
        if match:
            values.add(tuple(int(part) for part in match.groups()))
    return values


BLOCKED = _triples(ROOT / "data" / "skills_v26" / "holdout26.jsonl")
BLOCKED |= _triples(ROOT / "data" / "skills_v26" / "modpow_discovery.jsonl")
TRAINED = _trained_triples()

PUBLIC_VALUES = (
    (2, 10, 1000), (3, 5, 7), (5, 0, 13), (10, 3, 17), (0, 0, 7),
    (123, 456, 789),
)
VALIDATION_VALUES = (
    (17, 23, 31), (99, 100, 101), (256, 12, 1000), (1000, 7, 9973),
    (0, 5, 97), (13, 37, 1000003),
)
USED = set(PUBLIC_VALUES) | set(VALIDATION_VALUES)
assert not (USED & BLOCKED), "public/validation overlap holdout26/discovery"

rng = random.Random(64)
HIDDEN_TRIPLES: list[tuple[int, int, int]] = []
USED.add((997, 4999, 99991))
USED.add((999, 5000, 99989))
while len(HIDDEN_TRIPLES) < 26:
    triple = (rng.randint(101, 999), rng.randint(1000, 5000),
              rng.randint(1000, 99991))
    if triple in USED:
        continue
    USED.add(triple)
    HIDDEN_TRIPLES.append(triple)
HIDDEN_TRIPLES.extend([(997, 4999, 99991), (999, 5000, 99989)])
HIDDEN_TRIPLES[0] = (0, 0, 99983)
HIDDEN_TRIPLES[1] = (0, 12345, 99979)
assert not (set(HIDDEN_TRIPLES) & (BLOCKED | TRAINED)), \
    "hidden overlaps holdout/discovery/training triples"


def _case(triple: tuple[int, int, int]) -> dict:
    base, exponent, modulus = triple
    return {"args": [base, exponent, modulus],
            "expected": mod_pow(base, exponent, modulus)}


PUBLIC = [_case(triple) for triple in PUBLIC_VALUES]
VALIDATION = [_case(triple) for triple in VALIDATION_VALUES]
HIDDEN = [_case(triple) for triple in HIDDEN_TRIPLES]
