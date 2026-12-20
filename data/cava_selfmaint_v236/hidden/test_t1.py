"""Hidden tests for instruction_repair sentence boundary handling."""
from __future__ import annotations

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
