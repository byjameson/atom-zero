import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.instruction_check import check_reply, sentences


def test_decimal_number_is_not_a_sentence_boundary():
    assert sentences("It costs 3.14 dollars.") == 1
    row = {"type": "one_sentence", "check": {"max_words": 35}}
    assert check_reply(row, "It costs 3.14 dollars.") == (True, "words=5")


def test_url_is_not_a_sentence_boundary():
    assert sentences("Visit example.com now.") == 1


def test_real_sentence_boundaries_still_count():
    assert sentences("One. Two.") == 2
    assert sentences("Hello world.") == 1
    assert sentences("Wait... what?") == 2
