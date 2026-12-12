"""Tests for the packaged verifier pipeline."""
from __future__ import annotations

from atomzero.instruction_check import check_reply
from atomzero.instruction_verifier import parse_check, select_answer
from atomzero.verifier_pipeline import choose_answer


def test_parse_and_select_exact_words():
    prompt = "Return exactly 3 words: 'warm bread now'"
    parsed = parse_check(prompt)
    assert parsed == ("exact_words", {"count": 3})
    index, kind, check, passed = select_answer(
        prompt, ["warm bread", "warm bread now"])
    assert index == 1
    assert kind == "exact_words"
    assert passed == [False, True]


def test_choose_answer_prefers_a_passing_adapter():
    prompt = "Return exactly 3 words: 'warm bread now'"
    answers = {"base": "warm bread", "format": "warm bread now",
               "hard": "warm bread please"}
    source, answer, parsed, index = choose_answer(prompt, answers)
    assert source == "format"
    assert answer == "warm bread now"
    assert parsed[0] == "exact_words"
    assert index == 1


def test_choose_answer_falls_back_to_base_without_a_rule():
    source, answer, parsed, index = choose_answer(
        "How are you today?", {"base": "Fine.", "format": "OK",
                                "hard": "Sure."})
    assert (source, answer, parsed, index) == ("base", "Fine.", None, None)


def test_choose_answer_falls_back_when_no_candidate_passes():
    prompt = "Return exactly 3 words: 'warm bread now'"
    source, answer, parsed, index = choose_answer(
        prompt, {"base": "warm bread", "format": "x", "hard": "y"})
    assert source == "base"
    assert answer == "warm bread"
    assert index is None


def test_packaged_checker_rules():
    assert check_reply({"type": "number_only", "check": {"value": 42}},
                       "42")[0] is True
    assert check_reply({"type": "max_words", "check": {"max_words": 3}},
                       "one two three four")[0] is False
    assert check_reply({"type": "starts_with", "check": {"word": "sure"}},
                       "Sure, here it is.")[0] is True
