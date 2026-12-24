"""Hidden audit86 tests: skill_tools.date_offset boundary OverflowError."""
from decimal import Decimal

import pytest

from atomzero.skill_tools import SkillToolError, date_offset, parse_exact_skill


BOUNDARY_PROMPT = (
    "Starting from 9999-12-31, advance 100 days. "
    "What date do you reach? End with 'Answer: YYYY-MM-DD'."
)


def test_max_boundary_days_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("9999-12-31", days=100)


def test_min_boundary_negative_days_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("0001-01-01", days=-1)


def test_max_boundary_weeks_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("9999-12-25", weeks=1)


def test_min_boundary_negative_weeks_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("0001-01-05", weeks=-1)


def test_combined_offset_boundary_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("9999-12-20", days=10, weeks=2)


def test_huge_positive_days_at_max_boundary_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("9999-01-01", days=10**30)


def test_huge_negative_days_at_min_boundary_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("0001-12-31", days=-(10**30))


def test_decimal_nonfinite_like_offset_at_boundary_raises_skill_tool_error():
    with pytest.raises(SkillToolError):
        date_offset("9999-12-31", days=Decimal("100000"))


def test_parse_exact_skill_boundary_prompt_returns_none():
    assert parse_exact_skill(BOUNDARY_PROMPT) is None


def test_valid_near_max_boundary_offset():
    assert date_offset("2100-12-30", days=1) == "2100-12-31"
    assert date_offset("2100-12-31", days=0) == "2100-12-31"


def test_valid_near_min_boundary_offset():
    assert date_offset("1900-01-02", days=-1) == "1900-01-01"
    assert date_offset("1900-01-01", days=0) == "1900-01-01"


def test_regular_offsets_and_errors_unchanged():
    assert date_offset("2100-12-30", days=1) == "2100-12-31"
    assert date_offset("2100-12-24", weeks=1) == "2100-12-31"
    with pytest.raises(SkillToolError):
        date_offset("not-a-date", days=1)
