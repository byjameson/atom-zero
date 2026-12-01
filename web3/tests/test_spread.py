"""Cross-venue spread alignment and net-edge calculation."""
from __future__ import annotations

from dexresearch.ohlcv import Candle
from dexresearch.spread import align_bars, spread_result


def bars(prices: list[float], start: int = 0) -> list[Candle]:
    return [Candle(start + i * 10, price, price, price, price, 1.0)
            for i, price in enumerate(prices)]


def test_align_uses_common_timestamps() -> None:
    a = bars([10.0, 11.0, 12.0])
    b = bars([10.2, 10.8], start=10)
    rows = align_bars(a, b)
    assert [ts for ts, _, _ in rows] == [10, 20]


def test_spread_result_net_edge() -> None:
    a = bars([100.0, 100.0, 100.0])
    b = bars([101.0, 100.5, 99.5])
    result = spread_result(a, b, fee_a_bps=5, fee_b_bps=5,
                           slippage_bps=10)
    assert result.common_bars == 3
    assert result.positive_count == 2
    assert result.best is not None
    assert result.best.spread_pct == 1.0
    assert result.net_edge_bps == 100.0 - 30.0
    assert result.passed is True


def test_spread_below_costs_does_not_pass() -> None:
    result = spread_result(bars([100.0]), bars([100.1]),
                           fee_a_bps=25, fee_b_bps=25,
                           slippage_bps=20)
    assert result.passed is False
    assert result.net_edge_bps < 0
