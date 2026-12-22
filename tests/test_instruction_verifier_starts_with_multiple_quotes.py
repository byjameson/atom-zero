"""Hidden tests for instruction_verifier._parse_starts_with quote choice.

Defect: _parse_starts_with always returned the first quoted phrase in the
prompt. When a prompt first mentions a quoted example word and then gives the
actual opening-word instruction with another quoted word, parse_check chose
the example word, so select_answer accepted candidates starting with the wrong
word and rejected candidates starting with the requested word.
"""
from __future__ import annotations

import pytest

from atomzero.instruction_verifier import parse_check, select_answer


@pytest.mark.parametrize("prompt,word", [
    ("Use the word 'hello' in a sentence. "
     "Start your reply with 'Sure'.", "sure"),
    ('Use the word "hello" in a sentence. '
     'Start your reply with "Sure".', "sure"),
    ("Use 'hello' in a sentence; the reply's first word "
     "should be 'Sure'.", "sure"),
    ("Mention 'hello' in a sentence, then open your reply "
     "with 'Sure'.", "sure"),
    ("Mention 'hello', but the reply's first word must be 'Sure'.",
     "sure"),
])
def test_start_cue_quote_beats_earlier_quoted_example(prompt, word):
    assert parse_check(prompt) == ("starts_with", {"word": word})


def test_selector_rejects_wrong_leading_word_and_accepts_start_word():
    prompt = ("Use the word 'hello' in a sentence. "
              "Start your reply with 'Sure'.")
    chosen, kind, check, passed = select_answer(
        prompt, ["Hello there, here is a name.", "Sure, here is a name."])
    assert (chosen, kind, check) == (
        1, "starts_with", {"word": "sure"})
    assert passed == [False, True]


def test_control_start_cue_before_quote():
    assert parse_check(
        "Start your reply with 'Sure' and suggest a name for a diner."
    ) == ("starts_with", {"word": "sure"})


def test_control_open_with_quote():
    assert parse_check(
        "Open with 'Sure', then invent a name for a seed library."
    ) == ("starts_with", {"word": "sure"})


def test_control_say_first_quote():
    assert parse_check(
        "Say 'Alright' first, then name a dry stone walling crew."
    ) == ("starts_with", {"word": "alright"})


def test_control_opens_after_quote():
    assert parse_check(
        "The word 'Sure' opens your reply; then invent a name for a "
        "window-box gardening club."
    ) == ("starts_with", {"word": "sure"})


def test_control_front_after_quote():
    assert parse_check(
        "Answer with 'right' at the front, then name a birch observatory."
    ) == ("starts_with", {"word": "right"})


def test_control_reply_first_word_before_quote():
    assert parse_check(
        "The reply's first word should be 'Sure'; only then decide on a "
        "name for a finds processing room."
    ) == ("starts_with", {"word": "sure"})


def test_control_no_start_cue_returns_none():
    assert parse_check("Mention 'hello' in a sentence.") is None


def test_control_no_quotes_returns_none():
    assert parse_check("Start your reply with a greeting.") is None


def test_control_selector_simple_start_prompt_unchanged():
    prompt = "Start your reply with 'Sure' and name a diner."
    chosen, kind, check, passed = select_answer(
        prompt, ["How about Pip?", "Sure, how about Pip?"])
    assert (chosen, kind, check) == (1, "starts_with", {"word": "sure"})
    assert passed == [False, True]
