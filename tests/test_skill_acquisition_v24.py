"""Tests for the v24 trace data and final-answer extraction."""
from __future__ import annotations

import re
from datetime import date, timedelta

from research.skill_acquisition_v24 import build

NUMBER_RE = re.compile(r"\b\d+\b")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def test_v24_shapes_and_disjoint_templates():
    data = build(train_per_skill=20, holdout_per_skill=5, seed=7)
    assert len(data["arith_train"]) == 20
    assert len(data["date_train"]) == 20
    assert len(data["arith_holdout"]) == 5
    assert len(data["date_holdout"]) == 5
    assert {r["template"] for r in data["arith_train"]}.isdisjoint(
        {r["template"] for r in data["arith_holdout"]})
    assert {r["template"] for r in data["date_train"]}.isdisjoint(
        {r["template"] for r in data["date_holdout"]})


def test_traces_end_with_final_and_check():
    data = build(train_per_skill=10, holdout_per_skill=5, seed=9)
    for row in data["arith_holdout"] + data["date_holdout"]:
        assert row["answer"].endswith(f"Answer: {row['final']}")
        assert str(row["check"]["value"]) == str(row["final"])
    for row in data["arith_holdout"]:
        assert int(row["final"]) > 0


def test_arith_trace_math():
    data = build(train_per_skill=10, holdout_per_skill=5, seed=11)
    for row in data["arith_train"] + data["arith_holdout"]:
        template = row["template"]
        nums = [int(v) for v in NUMBER_RE.findall(row["prompt"])]
        if template == "a3":
            a, b, c = nums[:3]
            expected = a + b * c
        elif template == "h4":
            a, b, c = nums[:3]
            expected = a - c
        elif template in {"a2", "a5", "h2"}:
            a, b, c = nums[:3]
            expected = a * b + c
        else:
            a, b, c = nums[:3]
            expected = a * b - c
        assert int(row["final"]) == expected


def test_date_trace_math():
    data = build(train_per_skill=10, holdout_per_skill=5, seed=13)
    for row in data["date_train"] + data["date_holdout"]:
        base = date.fromisoformat(DATE_RE.search(row["prompt"]).group(0))
        nums = [int(v) for v in NUMBER_RE.findall(
            DATE_RE.sub(" ", row["prompt"]))]
        count = nums[0]
        template = row["template"]
        if template in {"d1", "h1"}:
            expected = base + timedelta(days=count)
        elif template in {"d2", "h2"}:
            expected = base - timedelta(days=count)
        elif template in {"d3", "h3"}:
            expected = base + timedelta(weeks=count)
        else:
            expected = base - timedelta(weeks=count)
        assert row["final"] == expected.isoformat()


def test_write_jsonl_newline_is_explicit(tmp_path):
    from research.skill_acquisition_v24 import write_jsonl

    rows = [{"a": 1}, {"a": 2}]
    crlf = write_jsonl(tmp_path / "crlf.jsonl", rows, "\r\n")
    lf = write_jsonl(tmp_path / "lf.jsonl", rows, "\n")
    assert (tmp_path / "crlf.jsonl").read_bytes().count(b"\r\n") == 2
    assert b"\r" not in (tmp_path / "lf.jsonl").read_bytes()
    assert crlf != lf
