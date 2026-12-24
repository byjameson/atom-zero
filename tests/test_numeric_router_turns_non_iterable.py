"""Hidden audit80 tests: numeric_router._turns non-iterable messages.

Target: atomzero/numeric_router.py::_turns. After str/dict handling, a truthy
non-iterable messages value reaches the for loop and raises TypeError out of
route_numeric and chat_server.numeric_answer instead of falling back to
{"handled": False} / None. Non-iterables must yield no turns; valid routing
for strings, lists, tuples, generators and dicts stays unchanged.
"""
from __future__ import annotations

from atomzero.chat_server import numeric_answer
from atomzero.numeric_router import _turns, route_numeric


# ---------------------------------------------------------------- defects

def test_defect_int_messages_not_handled():
    assert route_numeric(5) == {"handled": False}


def test_defect_float_messages_not_handled():
    assert route_numeric(3.14) == {"handled": False}


def test_defect_object_messages_not_handled():
    assert route_numeric(object()) == {"handled": False}


def test_defect_turns_non_iterable_returns_empty():
    assert _turns(5) == []
    assert _turns(object()) == []


def test_defect_numeric_answer_non_iterable_returns_none():
    assert numeric_answer(5) is None


# ---------------------------------------------------------------- controls

def test_control_none_zero_false_empty_unchanged():
    for messages in (None, 0, False, ""):
        assert route_numeric(messages) == {"handled": False}
    assert route_numeric([]) == {"handled": False}


def test_control_string_message_routing_unchanged():
    result = route_numeric("My budget is $500, can I spend $300?")
    assert result["handled"] is True
    assert result["kind"] == "budget"
    assert result["answer"] == "Yes, $300 is within your $500 budget."


def test_control_list_budget_routing_unchanged():
    result = route_numeric(["My budget is $500.", "Can I spend $650?"])
    assert result["answer"] == (
        "No, $650 is over your $500 budget by $150.")


def test_control_generator_messages_unchanged():
    def gen():
        yield "My budget is $500."
        yield "Can I spend $300?"

    result = route_numeric(gen())
    assert result["handled"] is True
    assert result["answer"] == "Yes, $300 is within your $500 budget."


def test_control_plain_chat_list_not_handled():
    assert route_numeric(["Hello! How are you today?"]) == {
        "handled": False}


def test_control_time_routing_unchanged():
    result = route_numeric([
        "I have 45 minutes.", "Can I do a 30-minute task?"])
    assert result["kind"] == "time"
    assert result["answer"] == (
        "Yes, 30 minutes fits in your 45-minute window.")
