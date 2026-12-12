"""Tests for the v25 deterministic skill tools."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from atomzero.skill_tools import (
    SkillToolError,
    date_offset,
    parse_exact_skill,
    safe_eval_int,
)
from research.skill_v25_probes import PROBES

ROOT = Path(__file__).resolve().parents[1]


def test_safe_eval_int_valid():
    assert safe_eval_int("2+3*4") == 14
    assert safe_eval_int("(2+3)*4") == 20
    assert safe_eval_int("10//3") == 3
    assert safe_eval_int("10%3") == 1
    assert safe_eval_int("-5+2") == -3
    assert safe_eval_int("2*(3+4)-1") == 13


@pytest.mark.parametrize("expression", [
    "2/3", "2**3", "x+1", "__import__('os')", "1.5+1", "abs(-2)",
    "a.b", "[1,2]", "1 if True else 2",
])
def test_safe_eval_int_rejects_non_contract(expression):
    with pytest.raises(SkillToolError):
        safe_eval_int(expression)


def test_safe_eval_int_rejects_bounds_and_zero_division():
    with pytest.raises(SkillToolError):
        safe_eval_int("10**12*10")
    with pytest.raises(SkillToolError):
        safe_eval_int("10//0")
    with pytest.raises(SkillToolError):
        safe_eval_int("10%0")


def test_date_offset_valid_and_range():
    assert date_offset("2032-01-04", days=30) == "2032-02-03"
    assert date_offset("2032-01-04", weeks=2) == "2032-01-18"
    assert date_offset("2032-03-01", days=-10) == "2032-02-20"
    for bad in ("2032-02-30", "1800-01-01", "not-a-date"):
        with pytest.raises(SkillToolError):
            date_offset(bad)
    with pytest.raises(SkillToolError):
        date_offset("2032-01-01", days=100000)


def test_all_holdout51_rows_parse_exactly():
    data = ROOT / "data" / "skills_v25"
    count = 0
    for name, skill in (("arith_holdout.jsonl", "arith"),
                        ("date_holdout.jsonl", "date")):
        for line in (data / name).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            parsed = parse_exact_skill(row["prompt"])
            assert parsed is not None, row["id"]
            assert parsed["skill"] == skill
            assert parsed["template"] == row["template"]
            assert parsed["final"] == str(row["check"]["value"])
            count += 1
    assert count == 200


def test_frozen_probes_return_none():
    for probe in PROBES:
        assert parse_exact_skill(probe["prompt"]) is None, probe["id"]


def test_marker_mismatch_returns_none():
    prompt = ("A store has 7 crates and buys 2 more. What is the total? "
              "Answer: <date>.")
    assert parse_exact_skill(prompt) is None


def test_nonpositive_result_returns_none():
    prompt = ("A farm collects 10 eggs and discards 99. How many eggs "
              "remain? End with 'Answer: <integer>'.")
    assert parse_exact_skill(prompt) is None
