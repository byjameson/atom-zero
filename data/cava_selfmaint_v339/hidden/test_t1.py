"""Hidden tests for expert_router._score marker word boundaries.

Defect: _score matched markers with plain substring checks, so document
markers matched inside longer words ("manual" in "manually", "policy" in
"policyholder") and code weak markers matched inside longer words ("file" in
"profile", "bug" in "debug", "function" in "functional"). Unrelated prose
could therefore be routed to the document expert, and false weak markers
inflated the code score.
"""
from __future__ import annotations

from atomzero.expert_router import guarded_route, route_text


def test_manually_is_not_document_marker():
    result = route_text("I manually washed the car.")
    assert result["expert"] == "abstain"
    assert result["scores"]["doc"] == 0


def test_policyholder_is_not_document_marker():
    result = route_text("The policyholder called yesterday.")
    assert result["expert"] == "abstain"
    assert result["scores"]["doc"] == 0


def test_policyholders_is_not_document_marker():
    result = route_text("The policyholders agreed.")
    assert result["expert"] == "abstain"
    assert result["scores"]["doc"] == 0


def test_manually_written_note_is_not_document_marker():
    result = route_text("This is a manually written note.")
    assert result["expert"] == "abstain"
    assert result["scores"]["doc"] == 0


def test_profile_is_not_code_marker():
    result = route_text("My profile is ready.")
    assert result["scores"]["code"] == 0


def test_debugged_is_not_code_marker():
    result = route_text("I debugged the issue.")
    assert result["scores"]["code"] == 0


def test_functional_is_not_code_marker():
    result = route_text("The functional group is stable.")
    assert result["scores"]["code"] == 0


def test_control_code_file_prompt_routes_code():
    prompt = "Fix this Python file so the tests pass. pytest"
    assert route_text(prompt)["expert"] == "code"


def test_control_document_question_routes_document():
    route = route_text("Which code authorizes the Orion launch?")
    assert route["expert"] == "document"
    assert route["scores"]["doc"] > route["scores"]["code"]


def test_control_plain_question_routes_document():
    assert route_text(
        "How often does the launch code rotate?")["expert"] == "document"


def test_control_arithmetic_routes_math():
    assert route_text("Calculate: 12 * 7")["expert"] == "math"
    assert route_text("What is 144 / 12?")["expert"] == "math"


def test_control_vague_requests_abstain():
    for text in ("hello", "do the thing", "fix it", "continue"):
        assert route_text(text)["expert"] == "abstain"


def test_control_guarded_route_code_file_test_signal():
    class _FakeDocumentRouter:
        def predict(self, text: str) -> dict:
            return {"expert": "document", "confidence": 0.9,
                    "scores": {"code": 0, "doc": 9, "math": 0}}

    text = ("Update the Python file that renders the policy table; the "
            "tests are in test_table.py.")
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "code"


def test_control_guarded_route_numeric_target_signal():
    class _FakeDocumentRouter:
        def predict(self, text: str) -> dict:
            return {"expert": "document", "confidence": 0.9,
                    "scores": {"code": 0, "doc": 9, "math": 0}}

    text = "How many business days is the claim target: 2 + 3?"
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "math"


def test_control_standalone_manual_word_still_routes_document():
    assert route_text("Read the manual before assembly.")["expert"] == (
        "document")
    assert route_text(
        "What is the refund policy?")["expert"] == "document"
