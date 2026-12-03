from __future__ import annotations

from pathlib import Path

from research.analyze_multi_seeds import _seed, _summary


def test_seed_parsing():
    assert _seed(Path("tmp/v24_s43_multi.json")) == 43
    assert _seed(Path("tmp/v25_s46_multi.json")) == 46
    assert _seed(Path("tmp/other.json")) == -1


def test_summary_mean_and_ci():
    result = _summary([0.99, 1.0, 1.0])
    assert result["n"] == 3
    assert result["mean"] == 0.9967
    assert result["ci95"] > 0
    assert _summary([1.0])["ci95"] == 0.0
