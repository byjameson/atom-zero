"""Hidden tests for knowledge_graph.extract_entities Turkish case dedup.

Defect: extract_entities de-duplicates with entity.lower(). Python lower() turns
Turkish dotted capital I into "i" + combining dot, so dotted-I spellings and
ASCII-I spellings of the same entity are kept twice, violating the module's
"Stable, case-insensitive de-duplication" contract and the repository's
turkish_lower rules.
"""
from __future__ import annotations

import json

from atomzero.knowledge_graph import extract_entities


def test_dotted_i_and_ascii_i_dedupe_keeps_first():
    assert extract_entities("\u0130stanbul and Istanbul") == ["\u0130stanbul"]


def test_ascii_i_first_then_dotted_i_dedupe_keeps_first():
    assert extract_entities("Istanbul and \u0130stanbul") == ["Istanbul"]


def test_dotted_and_ascii_i_uppercase_dedupe():
    assert extract_entities("\u0130zmir and IZMIR and Ankara") == [
        "\u0130zmir", "Ankara"]


def test_dotted_turkish_letters_dedupe():
    assert extract_entities("T\u00fcrkiye and T\u00dcRK\u0130YE") == [
        "T\u00fcrkiye"]


def test_mixed_case_city_with_punctuation_dedupe():
    assert extract_entities(
        "\u0130stanbul, Istanbul and Ankara.") == [
        "\u0130stanbul", "Ankara"]


def test_all_caps_dotted_i_dedupe_with_lowercase_spelling():
    assert extract_entities(
        "\u0130ZM\u0130R and izmir and IZMIR.") == ["\u0130ZM\u0130R"]


def test_control_english_entities_years_and_codes_unchanged():
    entities = extract_entities(
        "Ankara is the capital of Turkey. In 2024, New York hosted it. "
        "The launch code is L-7781.")
    for expected in ("Ankara", "Turkey", "New York", "2024", "L-7781"):
        assert expected in entities
    assert "The" not in entities


def test_control_single_dotted_turkish_entity_preserved():
    entities = extract_entities("\u0130stanbul is in Turkey.")
    assert entities == ["\u0130stanbul", "Turkey"]


def test_control_empty_and_stopword_inputs():
    assert extract_entities("") == []
    assert extract_entities(None) == []
    assert extract_entities("The and for with") == []


def test_control_identifier_lowercase_dedup_unchanged():
    assert extract_entities(
        "The launch code is L-7781 and l-7781.") == ["L-7781"]


def test_control_repeated_same_case_entity_dedup():
    assert extract_entities("Ankara, Ankara, Ankara.") == ["Ankara"]


def test_control_order_is_first_occurrence_order():
    assert extract_entities("Turkey, Ankara, \u0130stanbul.") == [
        "Turkey", "Ankara", "\u0130stanbul"]


def test_control_ascii_case_variants_dedup():
    assert extract_entities("Ankara, ANKARA.") == ["Ankara"]


def test_control_non_string_input_returns_empty():
    assert extract_entities(123) == []
    assert extract_entities(object()) == []


def test_control_deterministic_and_json_safe():
    text = "\u0130stanbul and Istanbul and Ankara in 2024."
    first = extract_entities(text)
    second = extract_entities(text)
    assert first == second
    assert json.dumps(first, ensure_ascii=False) == json.dumps(
        second, ensure_ascii=False)
