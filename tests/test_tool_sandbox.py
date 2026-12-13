"""Tests for the v26 tool sandbox."""
from __future__ import annotations

import pytest

from research.time_tool_tests import PUBLIC
from research.date_tool_tests import HIDDEN as DATE_HIDDEN
from research.tool_adapter_v26_dates import DATE_CODES
from research.tool_sandbox import (
    ToolSandboxError,
    extract_code,
    run_tests,
    static_check,
)

GOOD = """
def add_minutes(hhmm: str, minutes: int) -> str:
    hours, mins = (int(part) for part in hhmm.split(":"))
    total = (hours * 60 + mins + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"
"""

BAD = """
def add_minutes(hhmm: str, minutes: int) -> str:
    import os
    return hhmm
"""


def test_extract_code_from_fence():
    text = "Here is the tool:\n```python\n" + GOOD + "\n```\nDone."
    assert extract_code(text).startswith("def add_minutes")


def test_static_check_accepts_good_and_rejects_bad():
    static_check(GOOD)
    with pytest.raises(ToolSandboxError):
        static_check(BAD)
    with pytest.raises(ToolSandboxError):
        static_check("def other():\n    return 1\n")


def test_run_tests_good_and_bad():
    result = run_tests(GOOD, PUBLIC)
    assert result["passed"] == result["total"] == len(PUBLIC)
    bad = """
def add_minutes(hhmm: str, minutes: int) -> str:
    return hhmm
"""
    result = run_tests(bad, PUBLIC)
    assert result["passed"] < result["total"]


def test_extract_code_keeps_module_constant_and_function():
    code = extract_code(DATE_CODES[0], "weekday_of")
    assert code.startswith("from datetime import date")
    assert "WEEKDAYS" in code
    assert "def weekday_of" in code
    result = run_tests(code, DATE_HIDDEN, function="weekday_of")
    assert result["passed"] == result["total"]


def test_extract_code_stops_at_trailing_explanation():
    text = DATE_CODES[0] + "\n\nExamples:\nweekday_of('2026-12-13')"
    code = extract_code(text, "weekday_of")
    assert "Examples:" not in code
    assert "def weekday_of" in code


def test_extract_code_keeps_leading_module_constant():
    code = '''WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday")

from datetime import date


def weekday_of(value: str) -> str:
    return WEEKDAYS[date.fromisoformat(value).weekday()]
'''
    extracted = extract_code(code, "weekday_of")
    assert extracted.startswith("WEEKDAYS")
    result = run_tests(extracted, DATE_HIDDEN, function="weekday_of")
    assert result["passed"] == result["total"]
