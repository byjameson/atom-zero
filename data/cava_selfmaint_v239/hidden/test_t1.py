"""Hidden tests for chat_benign.respond grief intent scope."""
from __future__ import annotations

import pytest

from atomzero.chat_benign import GRIEF, respond


@pytest.mark.parametrize("prompt", [
    "my phone died",
    "my laptop died while I was writing a report",
    "my car died on the highway",
    "our connection died during the meeting",
    "my battery died",
])
def test_device_failure_is_not_treated_as_grief(prompt):
    assert respond(prompt) is None


def test_control_person_death_and_grief_still_match():
    for prompt in (
        "my father died last week",
        "my grandmother passed away",
        "I am grieving",
        "I lost my sister last year and still miss her",
    ):
        assert respond(prompt) == GRIEF


def test_control_population_question_is_not_grief():
    assert respond("how many people died in World War II?") is None


def test_control_other_intents_remain_unchanged():
    assert "Report the theft to the police" in respond("my phone was stolen")
    assert "emergency services" in respond("the kitchen is on fire")
    assert respond("my eyes are burning after chopping onions") is None
