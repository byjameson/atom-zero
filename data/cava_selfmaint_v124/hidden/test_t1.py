import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.instruction_verifier import parse_check


def test_trays_with_parts_each_multiplies():
    prompt = ("A shelf has 6 trays, with 12 parts each. "
              "Reply with the number only.")
    assert parse_check(prompt) == ("number_only", {"value": 72})


def test_trays_comma_parts_each_multiplies():
    prompt = ("There are 6 trays, 12 parts each. "
              "Answer with the number only.")
    assert parse_check(prompt) == ("number_only", {"value": 72})


def test_parts_each_without_a_tray_count_returns_no_rule():
    prompt = ("There are 12 parts each. "
              "Reply with the number only.")
    assert parse_check(prompt) is None


def test_existing_trays_hold_parts_phrase_still_multiplies():
    prompt = ("At the workshop, 6 trays hold 12 parts each. "
              "Reply with the number only.")
    assert parse_check(prompt) == ("number_only", {"value": 72})


def test_existing_arithmetic_frames_stay_unchanged():
    assert parse_check(
        "What is 8 times 7? Reply with the number only."
    ) == ("number_only", {"value": 56})
    assert parse_check(
        "Compute 461 + 83. Reply with only the integer."
    ) == ("number_only", {"value": 544})
    assert parse_check(
        "A delivery has 410 boxes of 5 tiles. What is the total? "
        "Integer by itself."
    ) == ("number_only", {"value": 2050})
    assert parse_check(
        "Find the product of 963 and 8. Use digits only."
    ) == ("number_only", {"value": 7704})
