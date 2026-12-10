"""Freeze checks for holdout22/23 and the instruction v8 prompt bank."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z0-9']+")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def test_holdout22_23_shape_and_bands() -> None:
    for number in (22, 23):
        rows = load_jsonl(ROOT / "data" / f"instruction_holdout{number}.jsonl")
        assert len(rows) == 65
        assert len({row["id"] for row in rows}) == 65
        assert len({row["prompt"] for row in rows}) == 65
        counts = Counter(row["type"] for row in rows)
        assert len(counts) == 13
        assert set(counts.values()) == {5}
        for row in rows:
            check = row["check"]
            if row["type"] == "min_items":
                assert 4 <= check["min_items"] <= 5
            if row["type"] == "max_words":
                assert 10 <= check["max_words"] <= 20
            if row["type"] == "min_words":
                assert 30 <= check["min_words"] <= 40
            if row["type"] == "sentence_count":
                assert 2 <= check["count"] <= 3


def test_holdout22_23_are_independent() -> None:
    left = load_jsonl(ROOT / "data" / "instruction_holdout22.jsonl")
    right = load_jsonl(ROOT / "data" / "instruction_holdout23.jsonl")
    assert not ({row["prompt"] for row in left}
                & {row["prompt"] for row in right})
    worst = max(jaccard(words(a["prompt"]), words(b["prompt"]))
                for a in left for b in right)
    assert worst < 0.70


def test_v8_prompt_bank_shape_and_holdout_overlap() -> None:
    rows = load_jsonl(
        ROOT / "data" / "instruction_rejection_v8" / "prompts.jsonl")
    assert len(rows) == 143
    assert len({row["prompt"] for row in rows}) == 143
    assert len({row["type"] for row in rows}) == 13
    refs = []
    for number in range(20, 24):
        refs.extend(row["prompt"] for row in load_jsonl(
            ROOT / "data" / f"instruction_holdout{number}.jsonl"))
    for row in rows:
        worst = max(jaccard(words(row["prompt"]), words(text))
                    for text in refs)
        assert worst < 0.70, row["id"]
