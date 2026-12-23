"""Hidden tests for relations._is_abbreviation_end single-letter initials.

Defect: _is_abbreviation_end accepted known abbreviations ("Dr.") and dotted
acronyms ("U.S.") but rejected a single-letter initial ("J."), so _sentences
split "J. Smith went home. He left." after the initial and "Dr. J. Smith ..."
after the initial too.
"""
from __future__ import annotations

from atomzero.relations import _is_abbreviation_end, _sentences


def test_single_letter_initial_is_abbreviation_end():
    assert _is_abbreviation_end("J.") is True
    assert _is_abbreviation_end("A.") is True
    assert _is_abbreviation_end("j.") is True


def test_initial_does_not_split_sentence():
    assert _sentences("J. Smith went home. He left.") == [
        "J. Smith went home.", "He left."]


def test_doctor_and_initial_do_not_split_sentence():
    assert _sentences("Dr. J. Smith went home. He left.") == [
        "Dr. J. Smith went home.", "He left."]


def test_multiple_initials_do_not_split_sentence():
    assert _sentences("J. R. Smith went home. He left.") == [
        "J. R. Smith went home.", "He left."]


def test_known_abbreviations_and_dotted_acronyms_still_merge():
    assert _is_abbreviation_end("Inc.") is True
    assert _is_abbreviation_end("Dr.") is True
    assert _is_abbreviation_end("U.S.") is True
    assert _sentences(
        "Acme Inc. was founded by Jane Doe. Jane Doe is the CEO of Acme."
    ) == [
        "Acme Inc. was founded by Jane Doe.",
        "Jane Doe is the CEO of Acme.",
    ]
    assert _sentences("U.S. Army is in France. It stayed.") == [
        "U.S. Army is in France.", "It stayed."]


def test_regular_words_still_end_sentences():
    assert _is_abbreviation_end("Smith.") is False
    assert _is_abbreviation_end("home.") is False
    assert _is_abbreviation_end("") is False
    assert _sentences("Smith went home. He left.") == [
        "Smith went home.", "He left."]
