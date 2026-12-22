"""Hidden tests for skill_tools.parse_exact_skill huge numeric operands.

Defect: parse_exact_skill converts matched arithmetic digits with int() before
the try/except, so a prompt whose numeric operand exceeds Python's integer
string conversion limit raises ValueError out of parse_exact_skill instead of
returning None as the module contract requires for malformed/out-of-range
prompts.
"""
from __future__ import annotations

import pytest

from atomzero.skill_tools import parse_exact_skill

HUGE = "9" * 5000

TEMPLATES = [
    ("A bakery packs {n} boxes of 2 rolls and sells 3. "
     "How many rolls remain? End with 'Answer: <integer>'."),
    ("A workshop has {n} shelves with 2 cans each and receives 3 more. "
     "What is the total? End with 'Answer: <integer>'."),
    ("A printer makes {n} pages per minute for 2 minutes; 3 pages jam. "
     "How many pages print? End with 'Answer: <integer>'."),
    ("A farm collects {n} eggs and discards 2. "
     "How many eggs remain? End with 'Answer: <integer>'."),
    ("A store has {n} crates and buys 2 more. "
     "What is the total? End with 'Answer: <integer>'."),
    ("A tank holds 100 litres; {n} cans of 2 litres are poured in. "
     "How many litres now? End with 'Answer: <integer>'."),
    ("A team fills {n} bags with 2 tools apiece, then takes out 3. "
     "What is the remaining tool count? End with 'Answer: <integer>'."),
    ("A library has {n} boxes of 2 books and donates 3. "
     "How many books remain? End with 'Answer: <integer>'."),
]


@pytest.mark.parametrize("template", TEMPLATES)
def test_huge_numeric_operand_returns_none(template):
    assert parse_exact_skill(template.format(n=HUGE)) is None


def test_control_valid_arithmetic_templates_still_parse():
    cases = [
        (TEMPLATES[0].format(n=3), "3"),
        (TEMPLATES[1].format(n=3), "9"),
        (TEMPLATES[2].format(n=3), "3"),
        (TEMPLATES[3].format(n=10), "8"),
        (TEMPLATES[4].format(n=7), "9"),
        (TEMPLATES[5].format(n=2), "104"),
        (TEMPLATES[6].format(n=4), "5"),
        (TEMPLATES[7].format(n=4), "5"),
    ]
    for prompt, expected in cases:
        parsed = parse_exact_skill(prompt)
        assert parsed is not None, prompt
        assert parsed["final"] == expected
        assert parsed["answer"] == f"Answer: {expected}"


def test_control_out_of_range_arithmetic_still_returns_none():
    big = "9" * 200
    assert parse_exact_skill(TEMPLATES[0].format(n=big)) is None
    assert parse_exact_skill(TEMPLATES[3].format(n=1)) is None


def test_control_date_prompt_and_marker_mismatch_unchanged():
    prompt = ("Starting from 2024-01-01, advance 2 days. "
              "What date do you reach? End with 'Answer: YYYY-MM-DD'.")
    parsed = parse_exact_skill(prompt)
    assert parsed is not None and parsed["final"] == "2024-01-03"
    mismatch = ("A store has 7 crates and buys 2 more. What is the total? "
                "Answer: <date>.")
    assert parse_exact_skill(mismatch) is None
    assert parse_exact_skill("") is None
