"""Hidden tests for format_router._one_sentence title-abbreviation truncation.

Defect: _one_sentence splits at the first regex sentence boundary without
recognising common title abbreviations or initials, so a reply beginning with
"Dr. Smith ..." or "J. K. Rowling ..." is truncated to "Dr." / "J." when the
user asks for one sentence.
"""
from __future__ import annotations

import pytest

from atomzero.format_router import _one_sentence, route_format


@pytest.mark.parametrize("reply, expected", [
    ("Dr. Smith went home. He rested.",
     "Dr. Smith went home."),
    ("Mr. Jones agreed. Then he left.",
     "Mr. Jones agreed."),
    ("Mrs. Ada Lovelace wrote it. She is famous.",
     "Mrs. Ada Lovelace wrote it."),
    ("Ms. Grace Hopper debugged it. It worked.",
     "Ms. Grace Hopper debugged it."),
    ("Prof. Lee explained the result. The class listened.",
     "Prof. Lee explained the result."),
])
def test_title_abbreviations_do_not_end_one_sentence(reply, expected):
    out = route_format(
        "Summarize this reply in one sentence: " + reply, reply)
    assert out == expected


def test_single_letter_initial_does_not_end_one_sentence():
    reply = "J. K. Rowling wrote it. She is British."
    assert route_format("Reply in one sentence: " + reply, reply) == (
        "J. K. Rowling wrote it.")


def test_multi_letter_initials_do_not_end_one_sentence():
    reply = "The U.S. Army arrived. The town was quiet."
    assert route_format("Give one sentence: " + reply, reply) == (
        "The U.S. Army arrived.")


def test_direct_one_sentence_helper_preserves_title():
    assert _one_sentence("Dr. Smith went home. He rested.") == (
        "Dr. Smith went home.")


def test_control_plain_first_sentence_is_kept():
    assert route_format(
        "Explain what a fuse does in one sentence.",
        "It melts to break the circuit. That protects the wiring.") == (
        "It melts to break the circuit.")


def test_control_lowercase_abbreviation_unchanged():
    reply = "Use e.g. a valve or a fuse."
    assert route_format("Summarize in one sentence.", reply) == reply


def test_control_decimal_is_not_a_sentence_boundary():
    reply = "The answer is 3.14 exactly. Done."
    assert _one_sentence(reply) == "The answer is 3.14 exactly."


def test_control_length_cap_still_applies():
    long_reply = " ".join(["word"] * 60) + "."
    out = route_format("One sentence: what does a valve do?", long_reply)
    assert out.endswith(".")
    assert len(out.split()) <= 35


def test_control_missing_punctuation_and_empty_inputs():
    assert _one_sentence("Hello there") == "Hello there."
    assert _one_sentence("") == ""
    assert route_format("hi", "") == ""
