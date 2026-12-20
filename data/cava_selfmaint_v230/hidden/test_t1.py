"""Hidden tests for identity_router single-message mapping handling."""
from __future__ import annotations

import pytest

from atomzero.chat_server import identity_answer
from atomzero.identity_router import route_identity


@pytest.mark.parametrize(("content", "kind"), [
    ("What is your name?", "name"),
    ("Who created you?", "creator"),
    ("What is Atom Zero?", "project"),
    ("Where do you run?", "where"),
    ("What is your purpose?", "capability"),
])
def test_route_identity_accepts_single_user_message_dict(content, kind):
    result = route_identity({"role": "user", "content": content})
    assert result["handled"] is True
    assert result["kind"] == kind
    assert result["answer"]


def test_identity_answer_wrapper_accepts_single_user_message_dict():
    result = identity_answer(
        {"role": "user", "content": "Who created you?"})
    assert result is not None
    assert result["source"] == "identity_tool"
    assert result["kind"] == "creator"
    assert "Atom Zero" in result["text"]


def test_control_list_and_string_inputs_unchanged():
    by_list = route_identity(["Who created you?"])
    by_str = route_identity("Who created you?")
    assert by_list == by_str
    assert by_list["handled"] is True
    assert by_list["kind"] == "creator"


def test_control_assistant_turns_ignored_and_context_followups_work():
    messages = [
        {"role": "user", "content": "Tell me about local AI."},
        {"role": "assistant", "content": "Atom Zero is a local assistant."},
        {"role": "user", "content": "Who created you?"},
    ]
    assert route_identity(messages)["kind"] == "creator"
    followup = [
        {"role": "user", "content": "What are you?"},
        {"role": "assistant", "content": "I am Atom Zero, a local assistant."},
        {"role": "user", "content": "Does that mean it still works if the "
                                    "network is down?"},
    ]
    assert route_identity(followup)["kind"] == "offline"


def test_control_plain_and_assistant_single_messages_not_handled():
    assert route_identity(
        {"role": "user", "content": "Hello! How are you today?"})[
        "handled"] is False
    assert route_identity(
        {"role": "assistant", "content": "Who created you?"})[
        "handled"] is False
    assert route_identity({})["handled"] is False
