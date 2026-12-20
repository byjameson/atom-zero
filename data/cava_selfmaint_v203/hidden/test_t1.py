"""Hidden tests for improvement._render_plan large integer priorities."""
from __future__ import annotations

import json

import pytest

from atomzero.improvement import _render_plan, build_plan


def test_render_plan_large_positive_integer_priority_does_not_overflow():
    huge = 10 ** 400
    plan = build_plan([{"kind": "x", "priority": huge, "count": 1}],
                      limit=1)
    text = _render_plan(plan)
    assert f"priority={huge}" in text
    assert text.startswith("Improvement plan (")
    assert "auto_apply: false" in text


def test_render_plan_large_negative_integer_priority_does_not_overflow():
    huge = -(10 ** 400)
    plan = build_plan([{"kind": "x", "priority": huge, "count": 1}],
                      limit=1)
    text = _render_plan(plan)
    assert f"priority={huge}" in text


def test_render_plan_keeps_exact_integer_priority_above_float_precision():
    exact = 2 ** 53 + 1
    plan = build_plan([{"kind": "a", "priority": exact, "count": 1}],
                      limit=1)
    text = _render_plan(plan)
    assert f"priority={exact}" in text
    assert "e+" not in text


@pytest.mark.parametrize("priority, rendered", [
    (70, "priority=70"),
    (72.5, "priority=72.5"),
    (0, "priority=0"),
])
def test_control_normal_integer_and_float_priorities_render_as_before(
        priority, rendered):
    plan = build_plan([{"kind": "x", "priority": priority, "count": 1}],
                      limit=1)
    text = _render_plan(plan)
    assert rendered in text
    assert "requires human approval: true" in text
    assert "acceptance:" in text
    payload = json.loads(json.dumps(plan))
    assert payload["actions"][0]["priority"] == priority


def test_control_empty_plan_rendering_is_unchanged():
    plan = build_plan([], limit=1)
    text = _render_plan(plan)
    assert "actions: 0" in text
    assert "No improvement actions" in text
    assert "weights_changed: false" in text
