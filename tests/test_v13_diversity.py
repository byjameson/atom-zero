"""Diversity guard for the v13 format rows.

The first v13 build had 320 unique prompts per family but only ~10 unique
answers, so a model could memorize ten answers. This guard requires near-row
diversity before the mix can be frozen.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIX = ROOT / "data" / "instruction_rejection_v13" / "train_mix.jsonl"
FAMILIES = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def _new_rows() -> list[dict]:
    return [json.loads(line) for line in MIX.read_text(
        encoding="utf-8").splitlines()
        if line.strip() and '"v13_format"' in line]


def test_v13_answers_are_near_unique():
    rows = _new_rows()
    assert len(rows) == 1600
    for family in FAMILIES:
        selected = [row for row in rows if row["type"] == family]
        answers = {row["messages"][1]["content"] for row in selected}
        assert len(selected) == 320, family
        assert len(answers) >= 300, (family, len(answers))


def test_v13_prompts_are_unique():
    rows = _new_rows()
    for family in FAMILIES:
        selected = [row for row in rows if row["type"] == family]
        prompts = {" ".join(row["messages"][0]["content"].lower().split())
                   for row in selected}
        assert len(prompts) == 320, family
