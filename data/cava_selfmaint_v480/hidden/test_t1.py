"""Hidden audit80 tests: briefing.render_plan malformed context types.

Target: atomzero/briefing.py::render_plan. Truthy non-iterable context raises
TypeError; dict context iterates keys and non-dict items raise AttributeError.
Only a list/tuple context with dict items should render evidence; malformed
context/types must be ignored, and valid evidence formatting stays unchanged.
"""
from __future__ import annotations

from atomzero.briefing import render_plan


# ---------------------------------------------------------------- defects

def test_defect_non_iterable_context_no_crash():
    assert render_plan({"text": "Plan", "context": 5}) == "Plan"


def test_defect_dict_context_not_iterated():
    assert render_plan({"text": "Plan", "context": {"a": 1}}) == "Plan"


def test_defect_string_context_not_char_iterated():
    assert render_plan({"text": "Plan", "context": "abc"}) == "Plan"


def test_defect_non_dict_items_ignored():
    assert render_plan(
        {"text": "Plan", "context": [None, "x", 5]}) == "Plan"


def test_defect_mixed_items_render_only_dicts():
    out = render_plan({
        "text": "Plan",
        "context": [None, {"snippet": "ok", "citation": "c"}],
    })
    assert out == "Plan\n\nEvidence:\n- ok (source: c)"


def test_defect_tuple_with_invalid_items_no_crash():
    out = render_plan({
        "text": "Plan",
        "context": (None, {"snippet": "ok", "citation": "c"}),
    })
    assert out == "Plan\n\nEvidence:\n- ok (source: c)"


# ---------------------------------------------------------------- controls

def test_control_single_valid_item_unchanged():
    out = render_plan({
        "text": "Plan",
        "context": [{"snippet": "x", "citation": "c"}],
    })
    assert out == "Plan\n\nEvidence:\n- x (source: c)"


def test_control_multiple_valid_items_order_unchanged():
    out = render_plan({
        "text": "Plan",
        "context": [{"snippet": "a", "citation": "c1"},
                    {"snippet": "b", "citation": "c2"}],
    })
    assert out == "Plan\n\nEvidence:\n- a (source: c1)\n- b (source: c2)"


def test_control_tuple_valid_context_rendered():
    out = render_plan({
        "text": "Plan",
        "context": ({"snippet": "x", "citation": "c"},),
    })
    assert out == "Plan\n\nEvidence:\n- x (source: c)"


def test_control_none_empty_missing_context_plan_only():
    assert render_plan({"text": "Plan"}) == "Plan"
    assert render_plan({"text": "Plan", "context": None}) == "Plan"
    assert render_plan({"text": "Plan", "context": []}) == "Plan"


def test_control_empty_snippet_citation_defaults():
    assert render_plan({"text": "Plan", "context": [{}]}) == (
        "Plan\n\nEvidence:\n-  (source: )")


def test_control_text_coercion_and_missing_text():
    assert render_plan({}) == ""
    assert render_plan({
        "text": 123,
        "context": [{"snippet": "x", "citation": "c"}],
    }) == "123\n\nEvidence:\n- x (source: c)"
