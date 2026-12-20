from __future__ import annotations

import pytest

from atomzero.chat_server import copy_answer
from atomzero.copy_router import detect_copy_request, route_copy
from atomzero.copy_tool import parse_rendered


def _body(pairs: list[tuple[str, str]]) -> str:
    return "; ".join(f"{key}={value}" for key, value in pairs)


def _prompt(fmt: str, pairs: list[tuple[str, str]]) -> str:
    body = _body(pairs)
    if fmt == "json":
        return (
            "Copy these pairs exactly into compact JSON: "
            f"[{body}]. Return only the JSON object with no prose or "
            "code fences.")
    if fmt == "kv":
        return (
            "Return only one line of semicolon-separated key=value pairs "
            f"with no prose: [{body}]. Copy every key and value exactly.")
    if fmt == "yaml":
        return (
            "Return only YAML with exactly these keys and values: "
            f"[{body}]. Do not add prose or code fences.")
    raise AssertionError(fmt)


JSON_PROMPT = _prompt("json", [
    ("alpha", "one"),
    ("beta", "two words"),
])
KV_PROMPT = _prompt("kv", [
    ("alpha", "one"),
    ("beta", "two words"),
])
YAML_PROMPT = _prompt("yaml", [
    ("alpha", "one"),
    ("beta", "two words"),
])


@pytest.mark.parametrize(
    ("prompt", "fmt", "expected"),
    [
        (JSON_PROMPT, "json", '{"alpha":"one","beta":"two words"}'),
        (KV_PROMPT, "kv", "alpha=one;beta=two words"),
        (YAML_PROMPT, "yaml", "alpha: one\nbeta: two words"),
    ],
)
def test_explicit_copy_requests_are_handled(prompt, fmt, expected):
    assert detect_copy_request(prompt) == fmt
    result = route_copy(prompt)
    assert result["handled"] is True
    assert result["format"] == fmt
    assert result["answer"] == expected
    assert result["pairs_count"] == 2
    assert result["reason"]


@pytest.mark.parametrize(
    ("prompt", "fmt"),
    [
        (
            "Copy these pairs exactly: [a=1; b=2]",
            "kv",
        ),
        (
            "Copy these pairs exactly: a=1; b=2",
            "kv",
        ),
        (
            "Return only compact JSON object with exactly these keys and "
            "values: [a=1; b=2]",
            "json",
        ),
        (
            "Copy this key=value pair exactly. Return only one line in the "
            "form key=value with no prose: [a=1; b=2]",
            "kv",
        ),
        (
            "Copy these pairs exactly: [format=json; mode=yaml]. Return "
            "only the result.",
            "kv",
        ),
    ],
)
def test_copy_format_detection(prompt, fmt):
    assert detect_copy_request(prompt) == fmt
    assert route_copy(prompt)["format"] == fmt


@pytest.mark.parametrize(
    "prompt",
    [
        "What is the population of Paris?",
        "Summarize the document about Apollo.",
        "How do I copy a file in PowerShell?",
        "Copy the launch code from the document.",
        "Explain this config: host=localhost; port=8080.",
        "Return only JSON.",
        "Compare the two policy documents.",
        "Write a short story about a robot.",
        "Can you copy these pairs exactly: [a=1; b=2]?",
    ],
)
def test_non_copy_prompts_are_not_handled(prompt):
    assert detect_copy_request(prompt) is None
    result = route_copy(prompt)
    assert result["handled"] is False
    assert result["format"] is None
    assert result["answer"] == ""
    assert result["pairs_count"] == 0


@pytest.mark.parametrize(
    "prompt",
    [
        (
            "Copy these pairs exactly into compact JSON: "
            "[alpha=one; broken]. Return only the JSON object."
        ),
        (
            "Return only YAML with exactly these keys and values: "
            "[alpha='unterminated; beta=two]."
        ),
        (
            "Copy these pairs exactly: "
            "[alpha=one; beta=two; gamma=three; delta=four; epsilon=five]."
        ),
        "Copy these pairs exactly: [only=one].",
    ],
)
def test_malformed_or_out_of_bound_pairs_fall_back(prompt):
    result = route_copy(prompt)
    assert result["handled"] is False
    assert result["answer"] == ""
    assert result["reason"]
    assert result["pairs_count"] in (0, 5)


def test_malformed_pairs_reason_is_specific():
    result = route_copy(
        "Copy these pairs exactly into compact JSON: "
        "[alpha=one; broken]. Return only the JSON object.")
    assert result["handled"] is False
    assert result["format"] == "json"
    assert "parse" in result["reason"].lower()


@pytest.mark.parametrize("pair_count", [2, 3, 4])
@pytest.mark.parametrize("fmt", ["json", "kv", "yaml"])
def test_pair_counts_round_trip(pair_count, fmt):
    pairs = []
    for index in range(pair_count):
        value = (f"multi word value {index}" if index % 2
                 else f"value{index}")
        pairs.append((f"key{index}", value))
    prompt = _prompt(fmt, pairs)
    result = route_copy(prompt)
    assert result["handled"] is True
    assert result["pairs_count"] == pair_count
    parsed = parse_rendered(result["answer"], fmt=fmt)
    assert list(parsed.items()) == pairs


def test_router_never_raises_on_bad_input():
    for prompt in (None, 123, [], {"prompt": "copy"}):
        assert detect_copy_request(prompt) is None
        result = route_copy(prompt)
        assert result["handled"] is False
        assert result["answer"] == ""


def test_copy_answer_helper_marks_provenance():
    result = copy_answer(JSON_PROMPT)
    assert result is not None
    assert result["source"] == "copy_tool"
    assert result["sources"] == []
    assert result["format"] == "json"
    assert result["pairs_count"] == 2
    assert result["text"] == '{"alpha":"one","beta":"two words"}'


def test_copy_answer_helper_falls_back_for_normal_prompts():
    assert copy_answer("What is the population of Paris?") is None
    assert copy_answer("Summarize the document about Apollo.") is None
    assert copy_answer(
        "Copy these pairs exactly: [broken].") is None


def test_a_malformed_bracket_block_does_not_produce_a_fake_answer():
    from atomzero.copy_router import route_copy

    result = route_copy("Copy exactly: [a=1; b=2; a=3]")
    assert result["handled"] is False


def test_a_negated_format_is_not_selected():
    from atomzero.copy_router import route_copy

    for prompt in (
            "Copy these pairs exactly: [a=1; b=2]. Do not use JSON, use YAML.",
            "Copy these pairs exactly: [a=1; b=2]. No JSON, output YAML."):
        assert route_copy(prompt)["format"] == "yaml"


def test_a_trailing_question_or_summary_is_not_routed():
    from atomzero.copy_router import route_copy

    assert route_copy(
        "Copy these pairs: a=1; b=2 - does that make sense?"
    )["handled"] is False
    assert route_copy(
        "Copy these pairs: a=1; b=2 then summarize them")["handled"] is False
    assert route_copy("Copy these pairs: a=1; b=2")["handled"] is True


def test_a_trailing_format_instruction_is_honoured():
    from atomzero.copy_router import route_copy

    as_json = route_copy("Copy these pairs: a=1; b=2 as JSON")
    assert as_json["format"] == "json"
    assert as_json["answer"] == '{"a":"1","b":"2"}'
    assert route_copy("Copy these pairs: a=1; b=2 into YAML")["format"] == "yaml"


def test_a_copy_instruction_after_the_pairs_is_honoured():
    from atomzero.copy_router import route_copy

    for prompt in ("a=1; b=2 - copy these pairs exactly",
                   "Here are the pairs: a=1; b=2. Copy them exactly."):
        result = route_copy(prompt)
        assert result["handled"] is True
        assert result["answer"] == "a=1;b=2"


"""Hidden tests for copy_router.detect_copy_request pair-content scanning."""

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
