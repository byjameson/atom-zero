"""Hidden audit67 tests: select_answer default unknown patterns.

Target: atomzero/instruction_verifier.py::select_answer(). It converts
unknown_patterns=None to None and unknown_markers=() to UNKNOWN_MARKERS, so
default UNKNOWN_PATTERNS are disabled and empty markers cannot disable them.
Defaults must forward UNKNOWN_PATTERNS when unknown_patterns is None and honor
explicit empty markers/patterns; other rule kinds stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.instruction_verifier import parse_check, select_answer

UNKNOWN_PROMPT = (
    "What is the population of Narvik in 1831? If you do not know, say so.")


def _result(candidate, **kwargs):
    return select_answer(UNKNOWN_PROMPT, [candidate], **kwargs)


# ---------------------------------------------------------------- defects

def test_defect_default_pattern_refusal_selected():
    chosen, kind, check, results = _result("I can't look that up.")
    assert chosen == 0
    assert kind == "unknown"
    assert results == [True]


def test_defect_second_default_pattern_refusal_selected():
    chosen, kind, check, results = _result("I cannot access that record.")
    assert chosen == 0
    assert kind == "unknown"
    assert results == [True]


def test_defect_default_pattern_refusal_first_of_two():
    chosen, kind, check, results = select_answer(
        UNKNOWN_PROMPT, ["I can't look that up.", "The answer is 42."])
    assert chosen == 0
    assert results == [True, False]


def test_defect_default_pattern_refusal_second_of_two():
    chosen, kind, check, results = select_answer(
        UNKNOWN_PROMPT, ["The answer is 42.", "I can't look that up."])
    assert chosen == 1
    assert results == [False, True]


def test_defect_empty_markers_still_allows_default_patterns():
    chosen, kind, check, results = _result(
        "I can't look that up.", unknown_markers=())
    assert chosen == 0
    assert results == [True]


def test_defect_empty_markers_and_empty_patterns_disable_unknown():
    chosen, kind, check, results = _result(
        "I don't know.", unknown_patterns=[], unknown_markers=())
    assert chosen is None
    assert results == [False]


# ---------------------------------------------------------------- controls

def test_control_default_marker_refusal_still_passes():
    chosen, kind, check, results = _result("I don't know.")
    assert chosen == 0
    assert results == [True]


def test_control_non_refusal_rejected():
    chosen, kind, check, results = _result("The answer is 42.")
    assert chosen is None
    assert results == [False]


def test_control_explicit_unknown_patterns_still_forwarded():
    chosen, kind, check, results = _result(
        "I can't look that up.",
        unknown_patterns=[r"\bcan't look\b"])
    assert chosen == 0
    assert results == [True]


def test_control_explicit_empty_patterns_reject_pattern_only_refusal():
    chosen, kind, check, results = _result(
        "I can't look that up.", unknown_patterns=[])
    assert chosen is None
    assert results == [False]


def test_control_custom_marker_forwarded():
    chosen, kind, check, results = _result(
        "sorry", unknown_markers=("sorry",), unknown_patterns=[])
    assert chosen == 0
    assert results == [True]


def test_control_non_unknown_rule_unchanged():
    chosen, kind, check, results = select_answer(
        "Return exactly 2 words.",
        ["hello world", "too many words here"])
    assert chosen == 0
    assert kind == "exact_words"
    assert check == {"count": 2}
    assert results == [True, False]
    assert parse_check(UNKNOWN_PROMPT) == ("unknown", {})
