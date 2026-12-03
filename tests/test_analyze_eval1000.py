from __future__ import annotations

from research.analyze_eval1000 import _bootstrap_delta, _final, _mcnemar


def test_final_uses_first_turn_useful_flag():
    assert _final({"turns": [{"useful": False}, {"useful": True}]}) == 0
    assert _final({"turns": [{"useful": True}, {"useful": False}]}) == 1
    assert _final({"turns": []}) == 0


def test_mcnemar_edge_cases():
    assert _mcnemar(0, 0) == 1.0
    assert 0.0 <= _mcnemar(2, 2) <= 1.0


def test_bootstrap_interval_ordered():
    lo, hi = _bootstrap_delta([1, 1, 0, 0], [1, 0, 1, 0], rounds=200)
    assert lo <= hi
