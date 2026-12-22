"""Hidden tests for instruction_repair._exact_words_candidate quote support.

Defect: the exact_words repair scanned only single-quoted phrases, while
parse_check accepts prompts whose target phrase is written with double quotes.
For prompts such as 'Return exactly 2 words: "warm bread"' the repair produced
no candidate even though the quoted phrase had the requested word count.
"""
from __future__ import annotations

from atomzero.instruction_repair import repair_candidates
from atomzero.instruction_verifier import parse_check


def test_double_quoted_exact_words_phrase_is_repaired():
    prompt = 'Return exactly 2 words: "warm bread"'
    parsed = parse_check(prompt)
    assert parsed == ("exact_words", {"count": 2})
    assert repair_candidates(
        prompt, parsed, ["wrong answer here"]) == [
        "wrong answer here", "warm bread"]


def test_double_quoted_phrase_with_trailing_period():
    prompt = 'Write exactly 3 words: "red blue green".'
    parsed = parse_check(prompt)
    assert parsed == ("exact_words", {"count": 3})
    assert repair_candidates(prompt, parsed, []) == ["red blue green"]


def test_double_quoted_scans_past_wrong_length_phrase():
    prompt = 'Return exactly 2 words: "too many words here" or "warm bread"'
    parsed = parse_check(prompt)
    assert repair_candidates(prompt, parsed, ["nope"]) == [
        "nope", "warm bread"]


def test_mixed_quotes_single_wrong_then_double_correct():
    prompt = "Return exactly 2 words: 'too many words here' or \"warm bread\""
    parsed = parse_check(prompt)
    assert repair_candidates(prompt, parsed, []) == ["warm bread"]


def test_double_quoted_whitespace_is_normalized():
    prompt = 'Return exactly 4 words: "  pale   linen table runner  ".'
    parsed = parse_check(prompt)
    assert repair_candidates(prompt, parsed, []) == [
        "pale linen table runner"]


def test_double_quoted_phrase_may_contain_apostrophe():
    prompt = 'Return exactly 3 words: "don\'t stop now"'
    parsed = parse_check(prompt)
    assert repair_candidates(prompt, parsed, []) == ["don't stop now"]


def test_control_single_quoted_phrase_still_repaired():
    prompt = "Return exactly 4 words: 'pale linen table runner'"
    parsed = parse_check(prompt)
    assert repair_candidates(prompt, parsed, ["a table runner"]) == [
        "a table runner", "pale linen table runner"]


def test_control_single_quoted_scans_past_wrong_length():
    prompt = "Return exactly 2 words: 'too many words here' or 'warm bread'"
    assert repair_candidates(prompt, parse_check(prompt), []) == [
        "warm bread"]


def test_control_single_quoted_wrong_count_is_ignored():
    prompt = "Return exactly 3 words: 'warm bread'"
    assert repair_candidates(
        prompt, parse_check(prompt), ["warm bread"]) == ["warm bread"]


def test_control_single_quoted_deduplicates_existing_phrase():
    prompt = "Return exactly 4 words: 'pale linen table runner'"
    candidates = ["other answer", "pale linen table runner", "other answer"]
    assert repair_candidates(prompt, parse_check(prompt), candidates) == [
        "other answer", "pale linen table runner"]


def test_control_double_quoted_wrong_count_is_ignored():
    prompt = 'Return exactly 3 words: "warm bread"'
    assert repair_candidates(
        prompt, parse_check(prompt), ["warm bread"]) == ["warm bread"]


def test_control_invalid_exact_word_counts_leave_candidates_unchanged():
    prompt = 'Return exactly 2 words: "warm bread"'
    for count in (0, -1, True, None, "bad"):
        assert repair_candidates(
            prompt, ("exact_words", {"count": count}), ["keep me"]) == [
            "keep me"]


def test_control_no_quoted_phrase_leaves_candidates_unchanged():
    prompt = "Return exactly 2 words about bread."
    assert repair_candidates(prompt, parse_check(prompt), ["warm bread"]) == [
        "warm bread"]


def test_control_missing_or_unsupported_parse_leaves_candidates_unchanged():
    candidates = ["one", "two"]
    assert repair_candidates(
        'Return exactly 2 words: "warm bread"', None, candidates) == candidates
    assert repair_candidates(
        "", ("min_words", {"min_words": 5}), candidates) == candidates


def test_control_double_quoted_phrase_already_present_is_deduplicated():
    prompt = 'Return exactly 4 words: "pale linen table runner"'
    candidates = ["other", "pale linen table runner"]
    assert repair_candidates(
        prompt, parse_check(prompt), candidates) == candidates
