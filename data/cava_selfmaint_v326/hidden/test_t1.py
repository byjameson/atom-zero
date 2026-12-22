"""Hidden tests for copy_router._detect_format negated format phrases.

Defect: _detect_format only stripped a negated format when the format word
directly followed "not/no/do not/never" (plus optional "use"). Common phrasings
such as "Not in JSON", "not as JSON", "instead of JSON" and "rather than JSON"
still matched the positive JSON/YAML regex, so route_copy rendered the wrong
format.
"""
from __future__ import annotations

import pytest

from atomzero.copy_router import detect_copy_request, route_copy

NEGATED_JSON = [
    "Copy these pairs not in JSON: a=1; b=2",
    "Copy these pairs, not in JSON: a=1; b=2",
    "Copy these pairs, not as JSON: a=1; b=2",
    "Copy these pairs, instead of JSON: a=1; b=2",
    "Copy these pairs, rather than JSON: a=1; b=2",
]


@pytest.mark.parametrize("prompt", NEGATED_JSON)
def test_negated_json_phrases_do_not_select_json(prompt):
    result = route_copy(prompt)
    assert result["handled"] is True
    assert result["format"] == "kv"


@pytest.mark.parametrize("prompt", [
    "Copy these pairs not in YAML: a=1; b=2",
    "Copy these pairs, not as YAML: a=1; b=2",
])
def test_negated_yaml_phrases_do_not_select_yaml(prompt):
    assert detect_copy_request(prompt) == "kv"


def test_detect_copy_request_negated_json_returns_kv():
    assert detect_copy_request(
        "Copy these pairs not in JSON: a=1; b=2") == "kv"


def test_route_copy_negated_json_renders_kv_answer():
    result = route_copy("Copy these pairs, not in JSON: a=1; b=2")
    assert result["answer"] == "a=1;b=2"


def test_control_positive_json_still_selected():
    result = route_copy("Copy these pairs: a=1; b=2 as JSON")
    assert result["handled"] is True
    assert result["format"] == "json"
    assert result["answer"] == '{"a":"1","b":"2"}'


def test_control_positive_yaml_still_selected():
    result = route_copy("Copy these pairs: a=1; b=2 into YAML")
    assert result["handled"] is True
    assert result["format"] == "yaml"


def test_control_existing_no_json_output_yaml_still_yaml():
    result = route_copy(
        "Copy these pairs exactly: [a=1; b=2]. No JSON, output YAML.")
    assert result["handled"] is True
    assert result["format"] == "yaml"


def test_control_do_not_use_json_still_kv():
    result = route_copy("Copy these pairs, do not use JSON: a=1; b=2")
    assert result["handled"] is True
    assert result["format"] == "kv"


def test_control_plain_copy_pairs_defaults_to_kv():
    result = route_copy("Copy these pairs: a=1; b=2")
    assert result["handled"] is True
    assert result["format"] == "kv"


def test_control_non_copy_prompts_still_unhandled():
    assert detect_copy_request(
        "Explain JSON with keys name and price.") is None
    assert route_copy("hello there")["handled"] is False
