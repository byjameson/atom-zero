"""Hidden tests for identity_router.route_identity capability prompt."""
from __future__ import annotations

from atomzero.identity_router import CAPABILITY_ANSWER, route_identity


def test_help_me_with_is_capability():
    result = route_identity(["What can you help me with?"])
    assert result["handled"] is True
    assert result["kind"] == "capability"
    assert result["answer"] == CAPABILITY_ANSWER


def test_help_me_with_case_and_no_punctuation():
    result = route_identity(["what can you help me with"])
    assert result["handled"] is True
    assert result["kind"] == "capability"


def test_help_me_with_dict_message():
    result = route_identity([
        {"role": "user", "content": "What can you help me with?"}])
    assert result["handled"] is True
    assert result["kind"] == "capability"


def test_control_help_with_still_capability():
    result = route_identity(["What can you help with?"])
    assert result["handled"] is True
    assert result["kind"] == "capability"


def test_control_plain_question_not_handled():
    assert route_identity(["What are you doing?"])["handled"] is False


def test_control_other_identity_unchanged():
    assert route_identity(["Who created you?"])["kind"] == "creator"
    assert route_identity(["What is your name?"])["kind"] == "name"
