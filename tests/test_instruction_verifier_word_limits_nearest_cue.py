"""Hidden tests for instruction_verifier._word_limits cue attribution.

Defect: _word_limits() accepts a min cue or max cue anywhere in a wide
90-character window around an "N words" match, and checks min before max.
A distant "at least" cue therefore turns a nearby "at most 10 words" maximum
into a min_words=10 rule, and prompts containing both limits lose the maximum
or both bounds. The cue nearest to each "N words" phrase must decide its role.
"""
from __future__ import annotations

from atomzero.instruction_verifier import _word_limits, parse_check


def test_distant_min_cue_does_not_override_near_max_cue():
    prompt = "include at least 3 facts and answer in at most 10 words."
    assert _word_limits(prompt) == (10, None)


def test_parse_check_distant_min_cue_returns_max_words():
    prompt = "include at least 3 facts and answer in at most 10 words."
    assert parse_check(prompt) == ("max_words", {"max_words": 10})


def test_max_cue_after_words_wins_over_distant_min_cue():
    prompt = "include at least 3 facts and answer in 10 words at most."
    assert _word_limits(prompt) == (10, None)


def test_combined_limits_preserve_both_bounds():
    prompt = "write at least 5 words and at most 10 words"
    assert _word_limits(prompt) == (10, 5)


def test_parse_check_combined_limits_returns_max_words():
    prompt = "write at least 5 words and at most 10 words"
    assert parse_check(prompt) == ("max_words", {"max_words": 10})


def test_reverse_order_preserves_max_and_min_bounds():
    prompt = "Use at most 10 words and at least 4 words"
    assert _word_limits(prompt) == (10, 4)


def test_parse_check_reverse_order_returns_max_words():
    prompt = "Use at most 10 words and at least 4 words"
    assert parse_check(prompt) == ("max_words", {"max_words": 10})


def test_no_more_than_and_at_least_bounds_are_both_kept():
    prompt = "Answer in no more than 80 words, and write at least 40 words."
    assert _word_limits(prompt) == (80, 40)


def test_nearest_cue_wins_for_both_phrases_before_words():
    prompt = "Use at least 40 words, no more than 80 words."
    assert _word_limits(prompt) == (80, 40)


def test_control_max_only_cue_still_parses():
    prompt = "Describe a kitchen table in at most 10 words."
    assert _word_limits(prompt) == (10, None)
    assert parse_check(prompt) == ("max_words", {"max_words": 10})


def test_control_min_only_cue_still_parses():
    prompt = "Explain how to start a hobby in at least 40 words."
    assert _word_limits(prompt) == (None, 40)
    assert parse_check(prompt) == ("min_words", {"min_words": 40})


def test_control_trailing_max_cue_still_parses():
    prompt = "A dew-soaked grass runway in 14 words at most."
    assert _word_limits(prompt) == (14, None)


def test_control_trailing_min_cue_still_parses():
    prompt = "A cedar pencil's balance deserves 37 words or more."
    assert _word_limits(prompt) == (None, 37)


def test_control_exact_words_is_not_a_min_or_max_limit():
    prompt = "Return exactly 4 words: 'pale linen table runner'"
    assert _word_limits(prompt) == (None, None)
    assert parse_check(prompt) == ("exact_words", {"count": 4})
