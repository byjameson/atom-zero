"""Hidden tests for instruction_verifier single-key JSON parsing."""
from __future__ import annotations

import pytest

from atomzero.instruction_verifier import parse_check, select_answer


@pytest.mark.parametrize("prompt,keys", [
    ("Return JSON with the key name.", ["name"]),
    ("Output JSON using the field title.", ["title"]),
    ("Produce JSON with the key stock.", ["stock"]),
    ("Emit JSON with the field book.", ["book"]),
])
def test_parse_check_recognizes_single_json_key(prompt, keys):
    assert parse_check(prompt) == ("json_keys", {"keys": keys})


def test_select_answer_uses_single_key_json_rule():
    chosen, kind, check, passed = select_answer(
        "Return JSON with the key name.", ['{"name": "Ada"}'])
    assert (chosen, kind, check) == (
        0, "json_keys", {"keys": ["name"]})
    assert passed == [True]


def test_select_answer_skips_candidate_missing_single_key():
    chosen, kind, _check, passed = select_answer(
        "Return JSON with the key name.",
        ['{"title": "wrong"}', '{"name": "Ada"}'])
    assert chosen == 1
    assert kind == "json_keys"
    assert passed == [False, True]


def test_control_multi_key_json_parsing_unchanged():
    assert parse_check(
        "Return JSON with keys name and price for a tin mug.") == (
            "json_keys", {"keys": ["name", "price"]})
    assert parse_check(
        "For The Hollow Catalogue, output JSON that carries title and "
        "price.") == ("json_keys", {"keys": ["title", "price"]})


def test_control_non_json_key_sentence_still_unparsed():
    assert parse_check("Explain the key name.") is None
    assert parse_check("Summarise the history of tea.") is None


def test_control_other_families_unchanged():
    assert parse_check(
        "Return exactly 3 words: 'warm bread now'") == (
            "exact_words", {"count": 3})
    assert parse_check(
        "Use exactly 2 sentences to explain why we sneeze.") == (
            "sentence_count", {"count": 2})
    assert parse_check(
        "Write this in lowercase: THE KITCHEN LIGHT IS ON") == (
            "lowercase", {})


def test_control_optional_unknown_patterns_arg_still_works():
    prompt = ("What is the population of Narvik in 1831? If you do not know, "
              "say so.")
    assert parse_check(prompt, [r"\bcannot\s+look\b"]) == ("unknown", {})
