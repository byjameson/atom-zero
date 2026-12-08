"""Pilot-level checks that do not need a model or dataset download."""
from __future__ import annotations

from research.expert_pilot import math_tasks, noisy_routing, wilson


def test_math_expert_passes_all_expressions() -> None:
    tasks = math_tasks()
    assert len(tasks) == 40
    assert all(task["passed"] for task in tasks)


def test_noisy_set_has_no_unsafe_routes() -> None:
    report = noisy_routing()
    assert report["total"] == 20
    assert report["unsafe"] == 0
    assert report["correct"] + report["abstained"] == 20


def test_wilson_interval_is_bounded() -> None:
    low, high = wilson(27, 60)
    assert 0.0 <= low < 0.45 < high <= 1.0
    assert wilson(0, 0) == [0.0, 0.0]
