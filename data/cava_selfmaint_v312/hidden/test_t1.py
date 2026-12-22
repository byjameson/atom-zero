"""Hidden tests for ChatHuman.format_skill count phrase boundary/overflow.

Defect: the count phrase regex lacked a leading word boundary, so words ending
in "count" ("discount to five", "account to three", "recount to five") matched
and returned a count list. An unbounded numeric target was also passed straight
to int(), so a >4300-digit target raised ValueError from format_skill/respond.
"""
from __future__ import annotations

from atomzero.chat_human import ChatHuman

HUGE_NUMBER = "9" * 5000
FALLBACK = "I do not have a language model loaded yet."


def _human(tmp_path) -> ChatHuman:
    return ChatHuman(tmp_path / "memory.json")


def test_format_skill_discount_phrase_is_not_a_count_request(tmp_path):
    assert _human(tmp_path).format_skill("apply discount to five items") is None


def test_format_skill_account_phrase_is_not_a_count_request(tmp_path):
    assert _human(tmp_path).format_skill("account to three") is None


def test_format_skill_recount_phrase_is_not_a_count_request(tmp_path):
    assert _human(tmp_path).format_skill("recount to five") is None


def test_format_skill_discount_from_one_to_twelve_is_not_count(tmp_path):
    assert _human(tmp_path).format_skill(
        "discount from one to twelve") is None


def test_format_skill_huge_numeric_target_returns_none(tmp_path):
    assert _human(tmp_path).format_skill(
        "count from one to " + HUGE_NUMBER) is None


def test_respond_discount_phrase_does_not_answer_with_count_list(tmp_path):
    reply = _human(tmp_path).respond("apply discount to five items")
    assert reply == FALLBACK
    assert not reply.startswith("One,")


def test_respond_huge_numeric_target_does_not_raise(tmp_path):
    reply = _human(tmp_path).respond("count from one to " + HUGE_NUMBER)
    assert reply == FALLBACK


def test_format_skill_huge_number_without_count_words_returns_none(tmp_path):
    assert _human(tmp_path).format_skill("account to " + HUGE_NUMBER) is None


def test_control_count_to_five(tmp_path):
    assert _human(tmp_path).format_skill("count to five") == (
        "One, two, three, four, five.")


def test_control_count_from_one_to_twelve(tmp_path):
    assert _human(tmp_path).format_skill("count from one to twelve") == (
        "One, two, three, four, five, six, seven, eight, nine, ten, "
        "eleven, twelve.")


def test_control_please_count_to_five(tmp_path):
    assert _human(tmp_path).format_skill("please count to five") == (
        "One, two, three, four, five.")


def test_control_out_of_range_count_returns_none(tmp_path):
    human = _human(tmp_path)
    assert human.format_skill("count to 13") is None
    assert human.format_skill("count to 0") is None


def test_control_other_format_skills_unchanged(tmp_path):
    human = _human(tmp_path)
    assert human.format_skill("be very brief: hello") == "Hi."
    assert human.format_skill("repeat after me: The book is on the desk.") == (
        "The book is on the desk.")


def test_control_respond_count_to_five_unchanged(tmp_path):
    assert _human(tmp_path).respond("count from one to five") == (
        "One, two, three, four, five.")
