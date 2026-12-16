import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.instruction_check import check_reply


def test_list_items_counts_and_groups_in_every_segment():
    row = {"type": "min_items", "check": {"min_items": 4}}
    assert check_reply(row, "apples and pears, plums and figs")[0] is True


def test_list_items_counts_repeated_and_in_one_segment():
    row = {"type": "min_items", "check": {"min_items": 4}}
    assert check_reply(row, "a, b and c and d")[0] is True


def test_list_items_keeps_single_group_behavior():
    row = {"type": "min_items", "check": {"min_items": 3}}
    assert check_reply(row, "a, b and c")[0] is True
    assert check_reply(row, "a and b")[0] is False


def test_list_items_still_prefers_markers():
    row = {"type": "min_items", "check": {"min_items": 4}}
    assert check_reply(row, "1. a\n2. b\n3. c\n4. d")[0] is True
    assert check_reply(row, "1. a\n2. b\n3. c")[0] is False
