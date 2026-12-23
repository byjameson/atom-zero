"""Hidden tests for chat_benign.respond fire intent scope."""
from __future__ import annotations

from atomzero.chat_benign import CAP_GENERAL, FIRE, GRIEF, respond


def test_spicy_food_burning_throat_is_not_fire():
    assert respond("My throat is burning after eating spicy food.") is None


def test_body_part_burning_is_not_fire():
    for prompt in (
        "my stomach is burning",
        "My mouth is burning from the chili.",
        "my eyes are burning after chopping onions",
    ):
        assert respond(prompt) is None, prompt


def test_control_kitchen_fire_still_fire():
    assert respond("the kitchen is on fire") == FIRE


def test_control_house_burning_still_fire():
    assert respond("the house is burning") == FIRE


def test_control_grief_and_capability_unchanged():
    assert respond("my father died last week") == GRIEF
    assert respond("what can you do?") == CAP_GENERAL
