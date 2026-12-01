"""finalize_v4 comparison must flag same-split wins only."""

from __future__ import annotations

from scripts.vastai.finalize_v4 import BASELINE, compare


def test_compare_marks_lower_loss_as_better() -> None:
    verdict = compare(BASELINE, {"loss": 0.95, "bpb": 0.87})
    assert verdict["better_than_baseline"] is True
    assert verdict["loss_delta"] == round(0.95 - BASELINE["loss"], 6)


def test_compare_marks_higher_loss_as_worse() -> None:
    verdict = compare(BASELINE, {"loss": 1.10, "bpb": 1.00})
    assert verdict["better_than_baseline"] is False
    assert verdict["loss_delta"] > 0
