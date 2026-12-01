"""Portfolio allocation and per-pool paper weights."""
from __future__ import annotations

from dexresearch.ohlcv import Candle
from dexresearch.paper_book import PaperBook, update_pool
from dexresearch.portfolio import (apply_allocations, score_candidate,
                                   select_allocations)


def entry(status: str = "paper", median: float = 1.0,
          drawdown: float = 2.0, profit_factor: float = 2.0,
          positive: int = 4, windows: int = 5, trades: int = 20) -> dict:
    return {
        "name": "TEST / USDT", "status": status, "security_ok": True,
        "metrics": {"profit_factor": profit_factor},
        "validation": {
            "median_return_pct": median,
            "worst_drawdown_pct": drawdown,
            "positive_windows": positive,
            "windows": [{}] * windows,
            "total_trades": trades,
        },
    }


def test_score_requires_paper_and_positive_median() -> None:
    assert score_candidate(entry()) is not None
    assert score_candidate(entry(status="watch")) is None
    assert score_candidate(entry(median=-0.5)) is None
    assert score_candidate(entry(trades=4)) is None


def test_selects_top_candidates_with_caps() -> None:
    registry = {"candidates": {
        "a": {**entry(median=2.0), "name": "A"},
        "b": {**entry(median=1.0), "name": "B"},
        "c": {**entry(median=3.0), "name": "C"},
        "d": {**entry(status="rejected"), "name": "D"},
    }}
    selected = select_allocations(registry, max_positions=2,
                                  per_position=0.3, max_gross=0.4)
    assert [item.name for item in selected] == ["C", "A"]
    assert [item.weight for item in selected] == [0.2, 0.2]


def test_apply_allocations_sets_weights() -> None:
    registry = {"candidates": {"a": entry()}}
    selected = select_allocations(registry)
    book = PaperBook()
    apply_allocations(book, selected)
    assert book.weights == {"a": 0.2}


def candles() -> list[Candle]:
    closes = [100.0] * 9 + [102.0] + [103.0 + i for i in range(12)]
    return [Candle(i * 3600_000, c, c * 1.01, c * 0.99, c, 1.0)
            for i, c in enumerate(closes)]


def test_paper_book_uses_pool_weight() -> None:
    book = PaperBook(equity=1000.0, position_fraction=0.1)
    book.weights["0xpool"] = 0.2
    update_pool(book, "0xpool", "TEST", candles(), lookback=2,
                trail_pct=5, hard_stop_pct=10, fee_bps=0,
                slippage_bps=0)
    position = book.positions["0xpool"]
    assert position["qty"] * position["entry"] == 200.0
