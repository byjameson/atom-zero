import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.instruction_check import check_reply, list_items


def test_wordless_reply_is_zero_items():
    assert list_items("**") == 0
    assert list_items("=:") == 0
    row = {"type": "min_items", "check": {"min_items": 1}}
    assert check_reply(row, "**") == (False, "items=0")


def test_real_items_are_still_counted():
    assert list_items("a, b, c") == 3
    row = {"type": "min_items", "check": {"min_items": 2}}
    assert check_reply(row, "a and b") == (True, "items=2")
