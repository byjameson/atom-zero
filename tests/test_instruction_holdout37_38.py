"""Integrity checks for frozen holdouts 37 and 38."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from research.instruction_holdout37 import CASES as H37
from research.instruction_holdout38 import CASES as H38

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "37": (ROOT / "data" / "instruction_holdout37.jsonl", H37,
           "5b249c16add7a9cb60c0f2c623310e7f7d8e1d21d92a1f3f2aa867d365539ee2"),
    "38": (ROOT / "data" / "instruction_holdout38.jsonl", H38,
           "700f7759329354b7809127368b342989b57e05b28f2106f969d7a189aef6ddbc"),
}

FAMILIES = {
    "bullet_count", "sentence_count", "lowercase", "exact_words",
    "max_words", "min_words", "min_items", "one_sentence", "json_keys",
    "number_only", "starts_with", "contains_all", "unknown",
}


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def test_frozen_sha_and_rows():
    for label, (path, cases, expected) in FILES.items():
        assert hashlib.sha256(
            path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected
        rows = _rows(path)
        assert len(rows) == 65, label
        assert rows == cases, f"JSONL and module CASES differ for {label}"


def test_family_shape_and_uniqueness():
    for label, (path, _cases, _sha) in FILES.items():
        rows = _rows(path)
        counts = Counter(row["type"] for row in rows)
        assert set(counts) == FAMILIES, label
        assert all(count == 5 for count in counts.values()), (label, counts)
        ids = [row["id"] for row in rows]
        prompts = [" ".join(row["prompt"].split()).lower() for row in rows]
        assert len(ids) == len(set(ids)), label
        assert len(prompts) == len(set(prompts)), label
