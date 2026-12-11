"""Freeze checks for holdout24/25 and the instruction v9 mix."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from research.instruction_rejection import (
    UNKNOWN_MARKERS_V2, check_reply)

ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z0-9']+")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def prompt_of(row: dict) -> str:
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return row.get("prompt") or row.get("user") or ""


def test_holdout24_25_shape_and_bands() -> None:
    for number in (24, 25):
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


def test_holdout24_25_independent_of_each_other_and_22_23() -> None:
    sets = {
        number: load_jsonl(
            ROOT / "data" / f"instruction_holdout{number}.jsonl")
        for number in (22, 23, 24, 25)
    }
    for left in (24, 25):
        for right, rows in sets.items():
            if right == left:
                continue
            assert not ({row["prompt"] for row in sets[left]}
                        & {row["prompt"] for row in rows})
            worst = max(jaccard(words(a["prompt"]), words(b["prompt"]))
                        for a in sets[left] for b in rows)
            assert worst < 0.70, (left, right, worst)


def test_v9_mix_shape_sources_and_holdout_overlap() -> None:
    mix = load_jsonl(
        ROOT / "data" / "instruction_rejection_v9" / "train_mix.jsonl")
    assert len(mix) == 2431
    sources = Counter(row.get("source") for row in mix)
    assert sources["v9_exact_answer"] == 359
    assert sources["safety_replay"] == 600
    assert sources["targeted"] == 472
    refs = []
    for number in range(20, 26):
        refs.extend(row["prompt"] for row in load_jsonl(
            ROOT / "data" / f"instruction_holdout{number}.jsonl"))
    for row in mix:
        text = prompt_of(row)
        assert text
        worst = max(jaccard(words(text), words(ref)) for ref in refs)
        assert worst < 0.70, row.get("source")


def test_v9_exact_answer_rows_pass_the_checker() -> None:
    mix = load_jsonl(
        ROOT / "data" / "instruction_rejection_v9" / "train_mix.jsonl")
    rows = [row for row in mix if row.get("source") == "v9_exact_answer"]
    assert len(rows) == 359
    for row in rows:
        answer = row["messages"][1]["content"]
        ok, note = check_reply(row, answer, UNKNOWN_MARKERS_V2)
        assert ok, (row.get("type"), note)
