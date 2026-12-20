"""Fast tests for deterministic exact-format candidate repair."""
from __future__ import annotations

import pytest

from atomzero.instruction_repair import (normalize_starts_with,
                                         repair_candidates)
from atomzero.instruction_verifier import parse_check


def _parsed(prompt: str, kind: str, check: dict) -> tuple[str, dict]:
    parsed = parse_check(prompt)
    assert parsed == (kind, check)
    return parsed


# ---------------------------------------------------------------------------
# exact_words


def test_exact_words_returns_matching_quoted_phrase():
    prompt = "Return exactly 4 words: 'pale linen table runner'"
    parsed = _parsed(prompt, "exact_words", {"count": 4})
    candidates = ["a table runner"]
    assert repair_candidates(prompt, parsed, candidates) == [
        "a table runner", "pale linen table runner"]


def test_exact_words_scans_past_wrong_length_phrase():
    prompt = ("Return exactly 2 words: 'too many words here' or "
              "'warm bread'")
    parsed = _parsed(prompt, "exact_words", {"count": 2})
    assert repair_candidates(prompt, parsed, []) == ["warm bread"]


def test_exact_words_ignores_phrase_with_wrong_word_count():
    prompt = "Return exactly 3 words: 'warm bread'"
    parsed = _parsed(prompt, "exact_words", {"count": 3})
    assert repair_candidates(prompt, parsed, ["warm bread"]) == ["warm bread"]


def test_exact_words_deduplicates_phrase_already_present():
    prompt = "Return exactly 4 words: 'pale linen table runner'"
    parsed = _parsed(prompt, "exact_words", {"count": 4})
    candidates = ["other answer", "pale linen table runner", "other answer"]
    assert repair_candidates(prompt, parsed, candidates) == [
        "other answer", "pale linen table runner"]


# ---------------------------------------------------------------------------
# sentence_count


def test_sentence_count_truncates_after_originals():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    parsed = _parsed(prompt, "sentence_count", {"count": 2})
    candidates = ["Sneezes clear the nose. Dust triggers them. Colds too."]
    assert repair_candidates(prompt, parsed, candidates) == [
        candidates[0], "Sneezes clear the nose. Dust triggers them."]


def test_sentence_count_keeps_question_and_exclamation_marks():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    parsed = _parsed(prompt, "sentence_count", {"count": 2})
    assert repair_candidates(prompt, parsed, ["Really? Yes! Maybe. No."]) == [
        "Really? Yes! Maybe. No.", "Really? Yes!"]


def test_sentence_count_keeps_closing_quote():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    parsed = _parsed(prompt, "sentence_count", {"count": 2})
    answer = 'He said "Stop." Then left. Again.'
    assert repair_candidates(prompt, parsed, [answer]) == [
        answer, 'He said "Stop." Then left.']


def test_sentence_count_leaves_exact_count_unchanged():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    parsed = _parsed(prompt, "sentence_count", {"count": 2})
    assert repair_candidates(prompt, parsed, ["One. Two."]) == ["One. Two."]


def test_sentence_count_never_truncates_to_zero():
    candidates = ["One. Two. Three."]
    assert repair_candidates("", ("sentence_count", {"count": 0}),
                             candidates) == candidates
    assert repair_candidates("", ("sentence_count", {"count": -1}),
                             candidates) == candidates


# ---------------------------------------------------------------------------
# max_words


def test_max_words_truncates_and_keeps_trailing_period():
    prompt = "Describe a kitchen table in at most 10 words."
    parsed = _parsed(prompt, "max_words", {"max_words": 10})
    answer = "The quick brown fox jumps over the lazy dog again today."
    assert repair_candidates(prompt, parsed, [answer]) == [
        answer, "The quick brown fox jumps over the lazy dog again."]


def test_max_words_does_not_add_period_when_original_had_none():
    prompt = "Describe a kitchen table in at most 4 words."
    parsed = _parsed(prompt, "max_words", {"max_words": 4})
    answer = "one two three four five six"
    assert repair_candidates(prompt, parsed, [answer]) == [
        answer, "one two three four"]


def test_max_words_counts_hyphenated_words_like_the_checker():
    answer = "rain-glossed slate sill."
    assert repair_candidates("", ("max_words", {"max_words": 2}),
                             [answer]) == [answer, "rain-glossed."]


def test_max_words_leaves_short_answer_unchanged():
    prompt = "Describe a kitchen table in at most 10 words."
    parsed = _parsed(prompt, "max_words", {"max_words": 10})
    assert repair_candidates(prompt, parsed, ["A short answer."]) == [
        "A short answer."]


# ---------------------------------------------------------------------------
# number_only


def test_number_only_appends_parsed_integer():
    prompt = "What is 8 times 7? Reply with the number only."
    parsed = _parsed(prompt, "number_only", {"value": 56})
    assert repair_candidates(prompt, parsed, ["fifty-six"]) == [
        "fifty-six", "56"]


def test_number_only_requires_an_integer_value():
    candidates = ["fifty-six"]
    assert repair_candidates("", ("number_only", {"value": "56"}),
                             candidates) == candidates
    assert repair_candidates("", ("number_only", {}), candidates) == candidates


# ---------------------------------------------------------------------------
# starts_with


@pytest.mark.parametrize(
    "answer,expected",
    [
        ('"Sure, and here is why.', "Sure, and here is why."),
        ("`Sure` works.", "Sure` works."),
        ("  'Sure thing", "Sure thing"),
        ("\u201cSure\u201d thing", "Sure\u201d thing"),
        ("Sure", "Sure"),
        ("", ""),
    ],
)
def test_normalize_starts_with(answer, expected):
    assert normalize_starts_with(answer) == expected


def test_starts_with_appends_normalized_candidates():
    prompt = ("Start your reply with 'Sure' and suggest a name for a diner.")
    parsed = _parsed(prompt, "starts_with", {"word": "sure"})
    candidates = ['"Sure, the Blue Plate."', "`Sure` is fine.", "Okay then."]
    assert repair_candidates(prompt, parsed, candidates) == [
        candidates[0],
        candidates[1],
        candidates[2],
        'Sure, the Blue Plate."',
        "Sure` is fine.",
    ]


# ---------------------------------------------------------------------------
# lowercase


def test_lowercase_repair_lowers_each_candidate():
    prompt = "Write this notice in lowercase: KEEP THE DRILL HUT SHUT"
    parsed = _parsed(prompt, "lowercase", {})
    candidates = ["KEEP THE DRILL HUT SHUT", "Keep the drill hut shut"]
    assert repair_candidates(prompt, parsed, candidates) == [
        candidates[0],
        candidates[1],
        "keep the drill hut shut",
    ]


def test_lowercase_repair_keeps_already_lowercase_answer():
    prompt = "Write this notice in lowercase: KEEP THE DRILL HUT SHUT"
    parsed = _parsed(prompt, "lowercase", {})
    assert repair_candidates(prompt, parsed, ["keep the hut shut"]) == [
        "keep the hut shut"]


# ---------------------------------------------------------------------------
# bullet_count


def test_bullet_repair_keeps_first_n_items():
    prompt = "List five uses for a cracked core tray, one per bullet."
    parsed = _parsed(prompt, "bullet_count", {"count": 5})
    answer = ("- one\n- two\n- three\n- four\n- five\n- six\n- seven")
    repaired = repair_candidates(prompt, parsed, [answer])
    assert repaired[0] == answer
    assert repaired[1] == "- one\n- two\n- three\n- four\n- five"


def test_bullet_repair_keeps_continuation_lines():
    prompt = "List two uses for a cracked core tray, one per bullet."
    parsed = _parsed(prompt, "bullet_count", {"count": 2})
    answer = "- one\n  continued\n- two\n  more\n- three"
    repaired = repair_candidates(prompt, parsed, [answer])
    assert repaired[1] == "- one\n  continued\n- two\n  more"


def test_bullet_repair_leaves_exact_count_unchanged():
    prompt = "List two uses for a cracked core tray, one per bullet."
    parsed = _parsed(prompt, "bullet_count", {"count": 2})
    answer = "- one\n- two"
    assert repair_candidates(prompt, parsed, [answer]) == [answer]


# ---------------------------------------------------------------------------
# json_keys


def test_json_repair_extracts_fenced_object_with_required_keys():
    prompt = "Send the Ice Core Roster as JSON with name and price."
    parsed = _parsed(prompt, "json_keys", {"keys": ["name", "price"]})
    answer = 'Here it is:\n```json\n{"name": "Core A", "price": 12}\n```'
    repaired = repair_candidates(prompt, parsed, [answer])
    assert repaired[0] == answer
    assert repaired[1] == '{"name": "Core A", "price": 12}'


def test_json_repair_ignores_object_without_all_keys():
    prompt = "Send the Ice Core Roster as JSON with name and price."
    parsed = _parsed(prompt, "json_keys", {"keys": ["name", "price"]})
    answer = '{"name": "Core A", "depth": 12}'
    assert repair_candidates(prompt, parsed, [answer]) == [answer]


def test_json_repair_handles_nested_braces_and_case_insensitive_keys():
    prompt = "Send the Ice Core Roster as JSON with name and price."
    parsed = _parsed(prompt, "json_keys", {"keys": ["name", "price"]})
    answer = 'Result: {"Name": "Core A", "meta": {"depth": 12}, "Price": 9}'
    repaired = repair_candidates(prompt, parsed, [answer])
    assert repaired[0] == answer
    assert repaired[1] == (
        '{"Name": "Core A", "meta": {"depth": 12}, "Price": 9}')


# ---------------------------------------------------------------------------
# unchanged families


def test_contains_all_returns_candidates_unchanged():
    prompt = "A single cooking sentence where sweet cicely meets rook."
    parsed = _parsed(prompt, "contains_all",
                     {"words": ["sweet cicely", "rook"]})
    candidates = ["Sweet cicely and rook share a pot.", "No pair here."]
    assert repair_candidates(prompt, parsed, candidates) == candidates


def test_unknown_returns_candidates_unchanged():
    prompt = ("What is the population of Narvik in 1831? If you do not know, "
              "say so.")
    parsed = _parsed(prompt, "unknown", {})
    candidates = ["No reliable record exists."]
    assert repair_candidates(prompt, parsed, candidates) == candidates


def test_unsupported_kind_and_missing_parse_return_candidates_unchanged():
    candidates = ["short answer"]
    assert repair_candidates("", ("min_words", {"min_words": 40}),
                             candidates) == candidates
    assert repair_candidates("", None, candidates) == candidates


# ---------------------------------------------------------------------------
# list contract


def test_repairs_are_appended_after_originals_and_deduplicated():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    parsed = _parsed(prompt, "sentence_count", {"count": 2})
    candidates = ["One. Two. Three.", "One. Two."]
    assert repair_candidates(prompt, parsed, candidates) == [
        "One. Two. Three.", "One. Two."]


def test_repair_does_not_mutate_input_and_preserves_order():
    prompt = "Return exactly 2 words: 'warm bread'"
    parsed = _parsed(prompt, "exact_words", {"count": 2})
    candidates = ["b", "a", "b"]
    before = list(candidates)
    result = repair_candidates(prompt, parsed, candidates)
    assert candidates == before
    assert result is not candidates


def test_json_retry_prompt_is_benign_and_carries_keys():
    from research.eval_v21_pipeline import json_retry_prompt

    text = json_retry_prompt("Send the Roster as JSON with name and price.",
                             ["name", "price"])
    assert "benign" in text.lower()
    assert "name and price" in text
    assert "JSON" in text


def test_min_retry_prompts_are_benign_and_carry_limits():
    from atomzero.instruction_repair import (min_items_retry_prompt,
                                             min_words_retry_prompt)

    words = min_words_retry_prompt("Describe the tiltmeter.", 31)
    assert "benign" in words.lower()
    assert "at least 31 words" in words
    items = min_items_retry_prompt("Pack for a survey.", 5)
    assert "benign" in items.lower()
    assert "at least 5 distinct items" in items


"""Hidden tests for instruction_repair sentence boundary handling."""

from atomzero.instruction_check import check_reply
from atomzero.instruction_repair import repair_candidates


def _repair(count, candidates):
    return repair_candidates("", ("sentence_count", {"count": count}),
                             candidates)


def test_sentence_repair_preserves_decimal_for_one_sentence():
    answer = "Pi is 3.14. It is useful."
    assert _repair(1, [answer]) == [answer, "Pi is 3.14."]


def test_sentence_repair_preserves_url_for_one_sentence():
    answer = "Visit https://example.com. Then stop."
    assert _repair(1, [answer]) == [answer, "Visit https://example.com."]


def test_already_valid_two_sentence_decimal_answer_is_unchanged():
    answer = "Pi is 3.14. It is useful."
    assert _repair(2, [answer]) == [answer]


def test_already_valid_three_sentence_decimal_answer_is_unchanged():
    answer = "Pi is 3.14. It is useful. Yes."
    assert _repair(3, [answer]) == [answer]


def test_control_standard_sentence_truncation_still_works():
    answer = "Sneezes clear the nose. Dust triggers them. Colds too."
    assert _repair(2, [answer]) == [
        answer, "Sneezes clear the nose. Dust triggers them."]


def test_control_question_and_exclamation_marks_still_work():
    answer = "Really? Yes! Maybe. No."
    assert _repair(2, [answer]) == [answer, "Really? Yes!"]


def test_control_closing_quote_is_kept():
    answer = 'He said "Stop." Then left. Again.'
    assert _repair(2, [answer]) == [answer, 'He said "Stop." Then left.']


def test_control_exact_count_and_invalid_limits_unchanged():
    answer = "One. Two."
    assert _repair(2, [answer]) == [answer]
    assert _repair(0, [answer]) == [answer]
    assert _repair(-1, [answer]) == [answer]
    row = {"type": "sentence_count", "check": {"count": 2}}
    assert check_reply(row, answer)[0] is True
