"""Tests for the v23 teacher-generated skill data."""
from __future__ import annotations

import re
from datetime import date, timedelta

from research.skill_acquisition_v23 import build

NUMBER_RE = re.compile(r"\b\d+\b")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def test_build_shapes_and_disjoint_templates():
    data = build(train_per_skill=20, holdout_per_skill=5, seed=7)
    assert len(data["arith_train"]) == 20
    assert len(data["date_train"]) == 20
    assert len(data["arith_holdout"]) == 5
    assert len(data["date_holdout"]) == 5
    train_arith = {row["template"] for row in data["arith_train"]}
    hold_arith = {row["template"] for row in data["arith_holdout"]}
    assert train_arith.isdisjoint(hold_arith)
    train_date = {row["template"] for row in data["date_train"]}
    hold_date = {row["template"] for row in data["date_holdout"]}
    assert train_date.isdisjoint(hold_date)


def test_holdout_checks_match_answers():
    data = build(train_per_skill=10, holdout_per_skill=5, seed=9)
    for row in data["arith_holdout"]:
        assert row["check"]["value"] == int(row["answer"])
        assert row["check"]["kind"] == "integer"
        assert row["split"] == "holdout"
        assert int(row["answer"]) > 0
    for row in data["date_holdout"]:
        assert row["check"]["value"] == row["answer"]
        assert row["check"]["kind"] == "iso_date"
        assert row["split"] == "holdout"
        assert date.fromisoformat(row["answer"])


def test_arithmetic_examples_are_computed_correctly():
    data = build(train_per_skill=10, holdout_per_skill=5, seed=11)
    for row in data["arith_train"] + data["arith_holdout"]:
        template = row["template"]
        if template in {"a3", "h3"}:
            continue
        numbers = [int(value) for value in NUMBER_RE.findall(row["prompt"])]
        assert len(numbers) >= 3
        a, b, c = numbers[:3]
        if template in {"a2", "a5", "h2"}:
            expected = a * b + c
        else:
            expected = a * b - c
        assert int(row["answer"]) == expected


def test_date_examples_are_computed_correctly():
    data = build(train_per_skill=10, holdout_per_skill=5, seed=13)
    for row in data["date_train"] + data["date_holdout"]:
        start = DATE_RE.search(row["prompt"]).group(0)
        numbers = [int(value) for value in NUMBER_RE.findall(
            DATE_RE.sub(" ", row["prompt"]))]
        assert numbers
        count = numbers[0]
        base = date.fromisoformat(start)
        template = row["template"]
        if template in {"d1", "d5", "d7", "h1"}:
            expected = base + timedelta(days=count)
        elif template in {"d2", "d6", "d8", "h2"}:
            expected = base - timedelta(days=count)
        elif template in {"d3", "h3"}:
            expected = base + timedelta(weeks=count)
        else:
            expected = base - timedelta(weeks=count)
        assert row["answer"] == expected.isoformat()
