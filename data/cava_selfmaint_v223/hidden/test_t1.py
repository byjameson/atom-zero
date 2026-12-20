"""Hidden tests for copy_router.detect_copy_request pair-content scanning."""
from __future__ import annotations

import pytest

from atomzero.copy_router import detect_copy_request, route_copy


@pytest.mark.parametrize(("prompt", "expected_fmt", "expected_answer"), [
    (
        "Copy these pairs exactly: [question=Is it ready?; answer=yes]",
        "kv",
        "question=Is it ready?;answer=yes",
    ),
    (
        "Copy these pairs exactly: [topic=summary notes; key=value]",
        "kv",
        "topic=summary notes;key=value",
    ),
    (
        "Copy these pairs exactly: [topic=explain plan; key=value]",
        "kv",
        "topic=explain plan;key=value",
    ),
    (
        "Copy these pairs exactly into JSON: [q=Is it ready?; a=1]",
        "json",
        '{"q":"Is it ready?","a":"1"}',
    ),
])
def test_copy_values_do_not_trigger_question_or_analysis_checks(
        prompt, expected_fmt, expected_answer):
    assert detect_copy_request(prompt) == expected_fmt
    result = route_copy(prompt)
    assert result["handled"] is True
    assert result["format"] == expected_fmt
    assert result["answer"] == expected_answer


def test_copy_intent_inside_pair_value_is_not_an_instruction():
    prompt = "Here are the pairs: [note=copy these pairs; a=1; b=2]."
    assert detect_copy_request(prompt) is None
    result = route_copy(prompt)
    assert result["handled"] is False
    assert result["answer"] == ""


def test_control_real_questions_and_summaries_still_rejected():
    for prompt in (
        "Copy these pairs: a=1; b=2 - does that make sense?",
        "Copy these pairs: a=1; b=2 then summarize them",
        "Can you copy these pairs exactly: [a=1; b=2]?",
        "Explain this config: host=localhost; port=8080.",
    ):
        assert detect_copy_request(prompt) is None
        assert route_copy(prompt)["handled"] is False


def test_control_valid_copy_requests_unchanged():
    prompt = "Copy these pairs exactly: [alpha=one; beta=two]"
    assert detect_copy_request(prompt) == "kv"
    result = route_copy(prompt)
    assert result["handled"] is True
    assert result["answer"] == "alpha=one;beta=two"

    trailing = "Here are the pairs: a=1; b=2. Copy them exactly."
    assert detect_copy_request(trailing) == "kv"
    assert route_copy(trailing)["answer"] == "a=1;b=2"

    as_json = "Copy these pairs: a=1; b=2 as JSON"
    assert route_copy(as_json)["format"] == "json"
    assert route_copy(as_json)["answer"] == '{"a":"1","b":"2"}'


def test_control_malformed_and_bad_inputs_unchanged():
    assert route_copy("Copy these pairs exactly: [broken].")["handled"] is False
    for bad in (None, 123, [], {"prompt": "copy"}):
        assert detect_copy_request(bad) is None
        assert route_copy(bad)["handled"] is False
