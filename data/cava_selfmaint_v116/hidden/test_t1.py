import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import pytest

from atomzero.skill_tools import SkillToolError, date_offset, parse_exact_skill


def test_huge_offsets_raise_skill_tool_error_and_prompts_return_none():
    with pytest.raises(SkillToolError):
        date_offset("2024-01-01", days=10**18)
    with pytest.raises(SkillToolError):
        date_offset("2024-01-01", weeks=10**18)
    with pytest.raises(SkillToolError):
        date_offset("2024-01-01", days=-(10**18))
    with pytest.raises(SkillToolError):
        date_offset("2024-01-01", weeks=-(10**18))

    assert parse_exact_skill(
        "Starting from 2024-01-01, advance 999999999999999999 days. "
        "What date do you reach? End with 'Answer: YYYY-MM-DD'."
    ) is None
    assert parse_exact_skill(
        "2024-01-01 plus 999999999999999999 weeks lands on which date? "
        "End with 'Answer: YYYY-MM-DD'."
    ) is None


def test_valid_offsets_and_range_checks_unchanged():
    assert date_offset("2032-01-04", days=30) == "2032-02-03"
    assert date_offset("2032-01-04", weeks=2) == "2032-01-18"
    assert date_offset("2032-03-01", days=-10) == "2032-02-20"
    with pytest.raises(SkillToolError):
        date_offset("2032-01-01", days=100000)

    parsed = parse_exact_skill(
        "Starting from 2024-01-01, advance 30 days. What date do you reach? "
        "End with 'Answer: YYYY-MM-DD'."
    )
    assert parsed == {
        "skill": "date", "template": "d1",
        "final": "2024-01-31", "answer": "Answer: 2024-01-31",
    }
