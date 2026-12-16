import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.hungry import clean_question


def test_long_question_retains_terminal_question_mark():
    question = clean_question("What " + ("x" * 320))
    assert len(question) <= 300
    assert len(question) == 300
    assert question.endswith("?")
    assert question.startswith("What x")

    already_question = clean_question(("Why " + ("a" * 320)) + "?")
    assert len(already_question) <= 300
    assert already_question.endswith("?")


def test_short_question_normalization_and_length_limits_unchanged():
    assert clean_question("") == ""
    assert clean_question("   ") == ""
    assert clean_question("Hi?") == ""
    assert clean_question("-  What   is   X?") == "What is X?"
    assert clean_question("What is the capital of France?") == (
        "What is the capital of France?")
    boundary = "Q" * 299
    assert clean_question(boundary) == boundary + "?"
    assert clean_question(boundary + "?") == boundary + "?"
