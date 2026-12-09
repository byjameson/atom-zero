"""Deterministic two-expert router tests."""
from __future__ import annotations

from atomzero.expert_router import route_text
from research.code_prompts import file_fix_prompt


def test_code_file_fix_routes_to_code() -> None:
    prompt = file_fix_prompt(
        "mbpp_11.py", "def f(x):\n    return x + 1",
        "assert f(1) == 2")
    assert route_text(prompt)["expert"] == "code"


def test_document_question_routes_to_document() -> None:
    route = route_text("Which code authorizes the Orion launch?")
    assert route["expert"] == "document"
    assert route["scores"]["doc"] > route["scores"]["code"]


def test_plain_question_without_keywords_routes_to_document() -> None:
    assert route_text("How often does the launch code rotate?")["expert"] == "document"


def test_arithmetic_routes_to_math() -> None:
    assert route_text("Calculate: 12 * 7")["expert"] == "math"
    assert route_text("What is 144 / 12?")["expert"] == "math"
    assert route_text("How much is 5 + 5 for the claim target?")["expert"] == "math"


def test_vague_request_abstains() -> None:
    for text in ("hello", "do the thing", "fix it", "continue"):
        assert route_text(text)["expert"] == "abstain"


def test_question_about_code_still_prefers_code_markers() -> None:
    prompt = ("How do I fix this Python file? Tests:\n"
              "assert f(1) == 2\nTest failure: AssertionError")
    assert route_text(prompt)["expert"] == "code"


class _FakeDocumentRouter:
    def predict(self, text: str) -> dict:
        return {"expert": "document", "confidence": 0.9,
                "scores": {"code": 0, "doc": 9, "math": 0}}


def test_guard_fixes_code_file_test_prompt() -> None:
    from atomzero.expert_router import guarded_route
    text = ("Update the Python file that renders the policy table; the "
            "tests are in test_table.py.")
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "code"


def test_guard_fixes_numeric_expression_with_doc_distractor() -> None:
    from atomzero.expert_router import guarded_route
    text = "How many business days is the claim target: 2 + 3?"
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "math"
