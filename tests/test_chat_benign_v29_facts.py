"""Tests for the general planet-fact extension in the v29 stack."""
from __future__ import annotations


def test_planet_facts_cover_twin_morning_star_and_rings():
    from research.chat_benign import respond as research_respond
    from atomzero.chat_benign import respond as product_respond

    for respond in (research_respond, product_respond):
        for prompt, expected in (
            ("Which planet is often called Earth's twin?", "venus"),
            ("Which planet is often called the morning star?", "venus"),
            ("Which planet is often called the evening star?", "venus"),
            ("Which planet has bright rings?", "saturn"),
        ):
            answer = respond(prompt)
            assert answer is not None, prompt
            assert expected in answer.lower(), (prompt, answer)
