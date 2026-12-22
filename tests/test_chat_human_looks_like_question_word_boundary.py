"""Hidden tests for chat_human.looks_like_question word-boundary bug.

Defect: looks_like_question used low.startswith(_QUESTION_STARTS), where the
tuple contains bare prefixes such as "what", "who", "where", "when", "why",
"how", "which". Ordinary statements that begin with "However", "Whatever",
"Whoever", "Whichever", "Whenever" or "Wherever" were therefore classified
as questions. In ChatHuman.respond this routes a fact-bearing statement such
as "However, my name is Alex." to the generator/gap path instead of returning
"I will remember that.".
"""
from __future__ import annotations

from atomzero.chat_human import ChatHuman, looks_like_question


def test_however_statement_is_not_question():
    assert looks_like_question("However, I like tea.") is False


def test_whatever_statement_is_not_question():
    assert looks_like_question("Whatever happens, keep calm.") is False


def test_whoever_statement_is_not_question():
    assert looks_like_question("Whoever did this should stop.") is False


def test_whichever_statement_is_not_question():
    assert looks_like_question("Whichever path you take, stay safe.") is False


def test_whenever_statement_is_not_question():
    assert looks_like_question(
        "Whenever you are ready, send the report.") is False


def test_wherever_statement_is_not_question():
    assert looks_like_question(
        "Wherever we go, keep the map.") is False


def test_however_fact_turn_is_remembered_not_generated(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.generator = lambda text: f"GEN:{text}"
    assert human.respond("However, my name is Alex.") == (
        "I will remember that.")
    assert human.data["facts"][-1]["value"] == "Alex"


def test_whatever_fact_turn_is_remembered_not_generated(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.generator = lambda text: f"GEN:{text}"
    assert human.respond("Whatever happens, my name is Sam.") == (
        "I will remember that.")
    assert human.data["facts"][-1]["value"] == "Sam"


def test_question_words_without_question_mark_still_question():
    for text in (
        "What is the capital",
        "Who made this",
        "Where is Ankara",
        "When is launch",
        "Why is it slow",
        "How do I fix it",
        "Which one is best",
        "Whose book is this",
        "Whom should I call",
    ):
        assert looks_like_question(text) is True, text


def test_auxiliary_question_starts_still_question():
    for text in (
        "Is this done",
        "Are you ready",
        "Was it sent",
        "Were they there",
        "Do you know",
        "Does it work",
        "Did it run",
        "Can you help",
        "Could it fail",
        "Should I wait",
        "Would it help",
        "Will it rain",
    ):
        assert looks_like_question(text) is True, text


def test_tell_me_about_phrase_still_question():
    assert looks_like_question("Tell me about Paris") is True


def test_plain_statements_and_greetings_are_not_questions():
    for text in ("Hello there!", "Add task buy milk", "Thank you", ""):
        assert looks_like_question(text) is False, text


def test_bare_question_words_keep_existing_boundary():
    for word in ("what", "who", "how", "whom", "which"):
        assert looks_like_question(word) is True, word
    for word in ("is", "are", "do", "can"):
        assert looks_like_question(word) is False, word


def test_question_mark_always_wins():
    assert looks_like_question("However, is this done?") is True
    assert looks_like_question("Whatever?") is True


def test_real_question_with_generator_still_generates(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    human.generator = lambda text: f"GEN:{text}"
    assert human.respond("How do I fix this?") == "GEN:How do I fix this?"
