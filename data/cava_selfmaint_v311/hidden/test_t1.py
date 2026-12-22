"""Hidden tests for adapter_candidates.build_candidate numeric overflow.

Defect: eval_ratio and seed validation caught only TypeError/ValueError, so an
oversized integer eval_ratio or an infinite float seed leaked OverflowError
instead of the documented ValueError.
"""
from __future__ import annotations

import pytest

from atomzero.adapter_candidates import build_candidate

HUGE = 10 ** 400


def _example(index: int, *, verified: bool = True) -> dict:
    return {
        "user": f"question {index}",
        "assistant": f"answer {index}",
        "verification": {"verified": verified, "promotable": True},
    }


def _examples(count: int = 4) -> list[dict]:
    return [_example(index) for index in range(count)]


def test_huge_positive_eval_ratio_raises_value_error():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=HUGE)


def test_huge_negative_eval_ratio_raises_value_error():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=-HUGE)


def test_huge_eval_ratio_with_seed_raises_value_error():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=HUGE, seed=13)


def test_positive_infinite_seed_raises_value_error():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=0.2, seed=float("inf"))


def test_negative_infinite_seed_raises_value_error():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=0.2, seed=float("-inf"))


def test_huge_ratio_and_infinite_seed_raise_value_error():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=HUGE, seed=float("inf"))


def test_control_valid_split_is_deterministic():
    first = build_candidate(_examples(), eval_ratio=0.25, seed=13)
    second = build_candidate(_examples(), eval_ratio=0.25, seed=13)
    assert first == second
    assert first["candidate_id"].startswith("ad-")
    metadata = first["metadata"]
    assert metadata["total_examples"] == 4
    assert metadata["train_examples"] == 3
    assert metadata["eval_examples"] == 1


def test_control_zero_eval_ratio_keeps_all_examples_in_train():
    candidate = build_candidate(_examples(), eval_ratio=0.0, seed=13)
    assert candidate["metadata"]["eval_examples"] == 0
    assert candidate["metadata"]["train_examples"] == 4
    assert candidate["eval"] == []


def test_control_single_example_has_no_eval_split():
    candidate = build_candidate([_example(0)], eval_ratio=0.5)
    assert candidate["metadata"]["eval_examples"] == 0
    assert candidate["metadata"]["train_examples"] == 1


def test_control_duplicate_examples_are_skipped():
    examples = [_example(0), _example(0), _example(1)]
    candidate = build_candidate(examples, eval_ratio=0.5)
    assert candidate["metadata"]["duplicates_skipped"] == 1
    assert candidate["metadata"]["total_examples"] == 2


def test_control_unverified_example_still_rejected():
    with pytest.raises(ValueError):
        build_candidate([_example(0, verified=False)], eval_ratio=0.2)


def test_control_nan_and_infinite_ratio_rejected():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=float("nan"))
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=float("inf"))


def test_control_out_of_range_ratio_rejected():
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=1.0)
    with pytest.raises(ValueError):
        build_candidate(_examples(), eval_ratio=-0.1)


def test_control_numeric_string_seed_equivalent_to_int():
    by_int = build_candidate(_examples(), eval_ratio=0.25, seed=13)
    by_str = build_candidate(_examples(), eval_ratio=0.25, seed="13")
    assert by_str == by_int
