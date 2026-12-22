"""Hidden tests for instruction_check._word_forms sibilant plurals.

Defect: the contains_all helper adds -s or -ies but never the regular -es
plural for singular sibilants (class -> classes, box -> boxes, bus -> buses,
match -> matches, dish -> dishes, glass -> glasses).
"""
from __future__ import annotations

import pytest

from atomzero.instruction_check import _word_forms, check_reply


def _row(*words):
    return {"type": "contains_all", "check": {"words": list(words)}}


@pytest.mark.parametrize("singular,plural", [
    ("class", "classes"),
    ("glass", "glasses"),
    ("box", "boxes"),
    ("bus", "buses"),
    ("match", "matches"),
    ("dish", "dishes"),
])
def test_singular_requirement_matches_regular_es_plural(singular, plural):
    assert check_reply(
        _row(singular), f"The {plural} are ready.") == (True, "missing=-")


def test_multiple_sibilant_words_match_plural_reply():
    assert check_reply(
        _row("class", "box"), "Classes use boxes.") == (True, "missing=-")


def test_direct_word_forms_include_es_plural():
    forms = _word_forms("box")
    assert {"box", "boxes"} <= forms


def test_plural_requirement_still_matches_singular_reply():
    assert check_reply(
        _row("classes"), "The class starts soon.") == (True, "missing=-")


def test_control_singular_exact_word_passes():
    assert check_reply(
        _row("class"), "The class starts soon.") == (True, "missing=-")


def test_control_y_to_ies_plural_still_passes():
    assert check_reply(
        _row("crowberry", "whitefish"),
        "A stew with crowberries and whitefish.") == (True, "missing=-")


def test_control_word_boundary_rejects_category_for_cat():
    assert check_reply(
        _row("cat"), "The category is empty.") == (False, "missing=cat")


def test_control_word_boundary_rejects_classroom_for_class():
    assert check_reply(
        _row("class"), "The classroom is empty.") == (
        False, "missing=class")


def test_control_missing_second_word_is_reported():
    assert check_reply(
        _row("class", "box"), "The class starts soon.") == (
        False, "missing=box")
