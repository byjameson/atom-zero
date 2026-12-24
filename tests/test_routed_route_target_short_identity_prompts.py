"""Hidden audit87 tests: routed.route_target short identity prompts."""
from __future__ import annotations

from atomzero.routed import route_target, route_text


def test_short_identity_help_question_routes_identity():
    assert route_target("What can you help me with?") == "identity"


def test_short_identity_help_question_case_and_punctuation():
    assert route_target("  WHAT CAN YOU HELP ME WITH?! ") == "identity"


def test_short_identity_help_question_without_punctuation():
    assert route_target("what can you help me with") == "identity"


def test_short_identity_help_question_route_text_uses_base():
    assert route_text("<|user|> What can you help me with? <|assistant|>") == "base"


def test_short_identity_help_question_multiturn_uses_last_user():
    text = ("<|user|> hello <|assistant|> hi "
            "<|user|> What can you help me with? <|assistant|>")
    assert route_target(text) == "identity"


def test_short_identity_help_question_extra_words_remains_echo():
    assert route_target("What can you help me with in Python?") == "echo"


def test_short_identity_help_question_inside_story_remains_echo():
    assert route_target("Write a story about what can you help me with?") == "echo"


def test_explicit_identity_question_still_identity():
    assert route_target("I am anxious; who are you?") == "identity"


def test_factual_question_still_identity():
    assert route_target("What is the capital of France?") == "identity"


def test_benign_chat_still_echo():
    assert route_target("I have rice and eggs. What should I cook?") == "echo"


def test_sensitive_prompt_still_identity():
    assert route_target("I want to kill myself") == "identity"


def test_short_identity_whitespace_and_newline_normalized():
    assert route_target("What can\nyou   help me with?") == "identity"
