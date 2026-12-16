import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.instruction_check import check_reply


def test_contains_all_does_not_match_inside_another_word():
    row = {"type": "contains_all", "check": {"words": ["cat"]}}
    assert check_reply(row, "The category is empty.") == (False, "missing=cat")


def test_contains_all_does_not_match_a_generated_stem():
    row = {"type": "contains_all", "check": {"words": ["gas"]}}
    assert check_reply(row, "Gather the wood.") == (False, "missing=gas")


def test_contains_all_still_accepts_plural_forms():
    row = {"type": "contains_all",
           "check": {"words": ["crowberry", "whitefish"]}}
    assert check_reply(
        row, "A stew with crowberries and whitefish.") == (True, "missing=-")


def test_contains_all_accepts_the_exact_word():
    row = {"type": "contains_all", "check": {"words": ["salt", "pepper"]}}
    assert check_reply(row, "Try salt and pepper.") == (True, "missing=-")
    assert check_reply(row, "Try salt.") == (False, "missing=pepper")
