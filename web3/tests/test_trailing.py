"""OHLCV parsing and trailing-stop mechanics."""
from __future__ import annotations

from dexresearch.ohlcv import Candle, parse_ohlcv
from dexresearch.trailing import (TrailingConfig, run_trailing,
                                  summarize_trailing)


def candles(closes: list[float]) -> list[Candle]:
    return [Candle(ts=i * 3600_000, open=close, high=close * 1.01,
                   low=close * 0.99, close=close, volume=1.0)
            for i, close in enumerate(closes)]


def test_parse_ohlcv_sorts_ascending() -> None:
    rows = [[2, 1, 1, 1, 1, 1], [1, 2, 2, 2, 2, 2]]
    parsed = parse_ohlcv(rows)
    assert [item.ts for item in parsed] == [1, 2]


def test_trailing_captures_uptrend_without_fixed_cap() -> None:
    closes = [100.0] * 9 + [102.0] + [103.0 + i for i in range(12)] + [112 - i for i in range(8)]
    result = run_trailing(candles(closes), TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, split=0.1,
        fee_bps=0, slippage_bps=0))
    assert result.trades
    assert result.final_equity > result.initial_equity
    assert result.trades[0].reason in {"trailing", "hard"}
    assert summarize_trailing(result)["best_trade_pct"] > 0


def test_trailing_no_entry_in_downtrend() -> None:
    closes = [200.0 - i for i in range(40)]
    result = run_trailing(candles(closes), TrailingConfig(
        lookback=2, trail_pct=5, split=0.1, fee_bps=0, slippage_bps=0))
    assert result.trades == []


def test_fees_reduce_trailing_result() -> None:
    closes = [100.0] * 9 + [102.0] + [103.0 + i for i in range(12)] + [112 - i for i in range(8)]
    free = run_trailing(candles(closes), TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, split=0.1,
        fee_bps=0, slippage_bps=0))
    paid = run_trailing(candles(closes), TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, split=0.1,
        fee_bps=50, slippage_bps=50))
    assert paid.final_equity < free.final_equity
