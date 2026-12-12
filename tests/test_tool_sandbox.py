"""Tests for the v26 tool sandbox."""
from __future__ import annotations

import pytest

from research.time_tool_tests import PUBLIC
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
