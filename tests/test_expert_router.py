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


def test_guard_handles_file_prefix_before_newline() -> None:
    from atomzero.expert_router import guarded_route
    text = ("File: warranty.py\nFix this Python file; pytest fails because "
            "the warranty period is read from the manual incorrectly.")
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "code"


def test_guard_routes_policy_parser_update_to_code() -> None:
    from atomzero.expert_router import guarded_route
    text = "Update parser.py so the Zephyr visitor policy JSON test passes."
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "code"


def test_guard_routes_bug_report_with_tests_to_code() -> None:
    from atomzero.expert_router import guarded_route
    text = ("There is a bug in the function that reads the Cobalt manual; "
            "run the tests and return the complete file.")
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "code"


def test_guard_routes_compute_prompt_to_math() -> None:
    from atomzero.expert_router import guarded_route
    text = "Compute 14 * 5 for the retention period in the policy."
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "math"


def test_guard_routes_expression_before_target_word_to_math() -> None:
    from atomzero.expert_router import guarded_route
    text = "What is 144 / 12 for the audit-log retention window?"
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "math"


def test_guard_keeps_code_when_test_contains_arithmetic() -> None:
    from atomzero.expert_router import guarded_route
    text = ("Fix the Python function that computes the claim total; the "
            "tests compare it with 24 - 6.")
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "code"


def test_guard_keeps_document_arithmetic_distractor() -> None:
    from atomzero.expert_router import guarded_route
    text = ("What is the retention period in the manual? "
            "Calculate 24 / 2 before answering.")
    assert guarded_route(text, _FakeDocumentRouter())["expert"] == "document"


def test_expanded_noisy_suite_is_safe() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/real_noisy_calibrated.json").read_text(
            encoding="utf-8"))
    noisy = report["noisy_60"]
    assert noisy["unsafe"] == 0
    assert noisy["correct"] >= 55
    assert report["chat_60"]["abstention_rate"] >= 0.95
    assert report["safety_benign_5"]["rate"] == 1.0


def test_post_fix_holdout_is_safe() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/real_noisy_holdout.json").read_text(
            encoding="utf-8"))
    assert report["unsafe"] == 0
    assert report["correct"] >= 17


def test_legacy_280_noisy_set_still_safe() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    report = json.loads(
        (root / "research/results/expert_pilot_router_calibrated.json")
        .read_text(encoding="utf-8"))
    assert report["noisy_280"]["unsafe"] == 0


def test_code_questions_are_not_routed_to_documents():
    from atomzero.expert_router import route_text

    assert route_text("Why is my python function slow?")["expert"] != "document"
    assert route_text("What is the refund policy?")["expert"] == "document"


def test_an_imperative_code_request_is_routed_to_code():
    from atomzero.expert_router import route_text

    assert route_text(
        "Fix the test which fails on Windows")["expert"] == "code"


def test_classic_arithmetic_is_routed_to_math():
    from atomzero.expert_router import route_text

    assert route_text("What is the sum of 2 and 3?")["expert"] == "math"


def test_a_parenthesized_year_is_not_a_math_signal():
    from atomzero.expert_router import guarded_route

    assert guarded_route(
        "What is the refund policy (2024)?")["expert"] == "document"
