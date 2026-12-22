"""Hidden tests for recall_router._turns single-message mapping handling.

Defect: route_recall accepted a string or a list of message dicts, but a single
message mapping was iterated as a dict (yielding its keys) instead of being
treated as one user message, unlike identity_router and numeric_router.
"""
from __future__ import annotations

from atomzero.chat_server import recall_answer
from atomzero.recall_router import route_recall


def test_single_user_message_dict_answers_name():
    result = route_recall({
        "role": "user",
        "content": "My name is Ada. What is my name?",
    })
    assert result["handled"] is True
    assert result["kind"] == "name"
    assert result["answer"] == "Ada."


def test_single_user_message_dict_answers_city():
    result = route_recall({
        "role": "user",
        "content": "I live in Izmir. Which city do I live in?",
    })
    assert result["handled"] is True
    assert result["kind"] == "city"
    assert result["answer"] == "Izmir."


def test_single_user_message_dict_answers_day():
    result = route_recall({
        "role": "user",
        "content": "Today is Sunday. What day is tomorrow?",
    })
    assert result["handled"] is True
    assert result["kind"] == "day"
    assert result["answer"] == "Tomorrow is Monday."


def test_single_user_message_dict_answers_preference():
    result = route_recall({
        "role": "user",
        "content": "I prefer coffee over water. What do I prefer?",
    })
    assert result["handled"] is True
    assert result["kind"] == "preference"
    assert result["answer"] == "coffee."


def test_single_user_message_dict_answers_pet():
    result = route_recall({
        "role": "user",
        "content": "My dog's name is Lucy. What is my dog's name?",
    })
    assert result["handled"] is True
    assert result["kind"] == "pet"
    assert result["answer"] == "Lucy."


def test_single_user_message_dict_answers_language():
    result = route_recall({
        "role": "user",
        "content": "Use Python for this project. What language are we using?",
    })
    assert result["handled"] is True
    assert result["kind"] == "language"
    assert result["answer"] == "Python."


def test_chat_server_wrapper_accepts_single_name_dict():
    result = recall_answer({
        "role": "user",
        "content": "My name is Ada. What is my name?",
    })
    assert result is not None
    assert result["source"] == "recall_tool"
    assert result["kind"] == "name"
    assert result["text"] == "Ada."


def test_chat_server_wrapper_accepts_single_day_dict():
    result = recall_answer({
        "role": "user",
        "content": "Today is Sunday. What day is tomorrow?",
    })
    assert result is not None
    assert result["source"] == "recall_tool"
    assert result["kind"] == "day"
    assert result["text"] == "Tomorrow is Monday."


def test_control_string_input_still_works():
    result = route_recall("My name is Ada. What is my name?")
    assert result["handled"] is True
    assert result["answer"] == "Ada."


def test_control_list_multiturn_still_works():
    result = route_recall([
        {"role": "user", "content": "My name is Ada."},
        {"role": "assistant", "content": "Nice to meet you, Ada."},
        {"role": "user", "content": "What is my name?"},
    ])
    assert result["handled"] is True
    assert result["answer"] == "Ada."


def test_control_list_assistant_turns_ignored():
    result = route_recall([
        {"role": "user", "content": "I live in Denizli."},
        {"role": "assistant", "content": "Which city do I live in?"},
    ])
    assert result["handled"] is False


def test_control_single_assistant_dict_not_handled():
    result = route_recall({
        "role": "assistant",
        "content": "My name is Ada. What is my name?",
    })
    assert result["handled"] is False


def test_control_single_plain_chat_dict_not_handled():
    result = route_recall({
        "role": "user",
        "content": "Hello! How are you today?",
    })
    assert result["handled"] is False


def test_control_empty_dict_and_fact_without_question_not_handled():
    assert route_recall({})["handled"] is False
    assert route_recall({
        "role": "user",
        "content": "My name is Ada.",
    })["handled"] is False
