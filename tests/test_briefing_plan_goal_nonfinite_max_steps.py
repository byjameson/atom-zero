"""Hidden audit67 tests: briefing.plan_goal non-finite max_steps.

Target: atomzero/briefing.py::plan_goal(). int(max_steps) on inf/-inf raises
OverflowError, which is not caught by except (TypeError, ValueError), so the
documented fallback to 3 steps is skipped. Non-finite max_steps must fall back
to 3 like nan/bad strings; valid/clamping controls stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.briefing import plan_goal


def _fallback():
    return plan_goal("test goal", None, max_steps="bad")


# ---------------------------------------------------------------- defects

def test_defect_positive_inf_max_steps_falls_back():
    result = plan_goal("test goal", None, max_steps=float("inf"))
    assert result == _fallback()
    assert len(result["suggested_tasks"]) == 3


def test_defect_negative_inf_max_steps_falls_back():
    result = plan_goal("test goal", None, max_steps=float("-inf"))
    assert result == _fallback()


def test_defect_inf_with_docs_none_returns_plan():
    result = plan_goal("ship release", None, max_steps=float("inf"))
    assert len(result["suggested_tasks"]) == 3
    assert result["weights_changed"] is False


def test_defect_large_float_literal_falls_back():
    value = float("1e400")
    assert value == float("inf")
    assert plan_goal("test goal", None, max_steps=value) == _fallback()


def test_defect_inf_equals_nan_fallback():
    assert plan_goal("test goal", None, max_steps=float("inf")) == (
        plan_goal("test goal", None, max_steps=float("nan")))


# ---------------------------------------------------------------- controls

def test_control_nan_and_bad_string_fallback_unchanged():
    assert plan_goal("test goal", None, max_steps=float("nan")) == _fallback()
    assert plan_goal("test goal", None, max_steps="bad") == _fallback()


def test_control_valid_max_steps_counts_unchanged():
    assert len(plan_goal("test goal", None, max_steps=1)["suggested_tasks"]) == 1
    assert len(plan_goal("test goal", None, max_steps=2)["suggested_tasks"]) == 2
    assert len(plan_goal("test goal", None, max_steps=6)["suggested_tasks"]) == 3


def test_control_zero_clamps_to_one():
    result = plan_goal("test goal", None, max_steps=0)
    assert len(result["suggested_tasks"]) == 1


def test_control_negative_clamps_to_one():
    result = plan_goal("test goal", None, max_steps=-5)
    assert len(result["suggested_tasks"]) == 1


def test_control_goal_validation_unchanged():
    with pytest.raises(ValueError, match="goal is required"):
        plan_goal("x", None, max_steps=3)
    with pytest.raises(ValueError, match="goal is too long"):
        plan_goal("x" * 501, None, max_steps=3)
