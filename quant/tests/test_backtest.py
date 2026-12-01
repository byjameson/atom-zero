"""Entry timing, TP/SL ordering, time stop and costs."""
from __future__ import annotations

import pytest

from quantbot.backtest import BacktestConfig, run_backtest
from quantbot.costs import CostModel
from quantbot.risk import RiskConfig
from quantbot.types import Bar


def bar(i: int, o: float, h: float, l: float, c: float) -> Bar:
    return Bar(ts=1_700_000_000_000 + i * 60_000,
               open=o, high=h, low=l, close=c, volume=1.0)


def cfg(**kwargs) -> BacktestConfig:
    values = dict(
        initial_equity=1000.0,
        cost_model=CostModel(taker_fee_bps=0.0, slippage_bps=0.0),
        risk=RiskConfig(),
    )
    values.update(kwargs)
    return BacktestConfig(**values)


def test_entry_is_next_bar_and_target_is_one_percent() -> None:
    bars = [
        bar(0, 100, 100.5, 99.5, 100),
        bar(1, 100, 100.5, 99.5, 100),
        bar(2, 100, 102.0, 99.9, 101),
        bar(3, 101, 101.5, 100.5, 101),
    ]
    result = run_backtest(bars, [0, 1, 0, 0], cfg())
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.entry_ts == bars[2].ts
    assert trade.reason == "target"
    assert trade.pnl == pytest.approx(10.0)
    assert trade.pnl_pct_equity == pytest.approx(1.0)


def test_stop_is_one_percent_and_wins_ties() -> None:
    bars = [
        bar(0, 100, 100.5, 99.5, 100),
        bar(1, 100, 100.5, 99.5, 100),
        bar(2, 100, 101.5, 98.0, 99),
        bar(3, 99, 99.5, 98.5, 99),
    ]
    result = run_backtest(bars, [0, 1, 0, 0], cfg())
    trade = result.trades[0]
    assert trade.reason == "stop"
    assert trade.pnl == pytest.approx(-10.0)
    assert trade.pnl_pct_equity == pytest.approx(-1.0)


def test_time_stop_closes_at_close() -> None:
    bars = [bar(i, 100, 100.2, 99.8, 100) for i in range(6)]
    result = run_backtest(bars, [0, 1, 0, 0, 0, 0],
                          cfg(risk=RiskConfig(max_hold_bars=2)))
    assert len(result.trades) == 1
    assert result.trades[0].reason == "time"
    assert result.trades[0].pnl == pytest.approx(0.0)


def test_short_target() -> None:
    bars = [
        bar(0, 100, 100.5, 99.5, 100),
        bar(1, 100, 100.5, 99.5, 100),
        bar(2, 100, 100.2, 98.0, 99),
        bar(3, 99, 99.5, 98.5, 99),
    ]
    result = run_backtest(bars, [0, -1, 0, 0], cfg())
    trade = result.trades[0]
    assert trade.side == -1
    assert trade.reason == "target"
    assert trade.pnl == pytest.approx(10.0)


def test_opposite_signal_exits_at_open() -> None:
    bars = [bar(i, 100, 100.2, 99.8, 100) for i in range(5)]
    result = run_backtest(bars, [0, 1, -1, 0, 0], cfg())
    assert len(result.trades) == 1
    assert result.trades[0].reason == "signal"


def test_costs_reduce_profit() -> None:
    bars = [
        bar(0, 100, 100.5, 99.5, 100),
        bar(1, 100, 100.5, 99.5, 100),
        bar(2, 100, 102.0, 99.9, 101),
        bar(3, 101, 101.5, 100.5, 101),
    ]
    free = run_backtest(bars, [0, 1, 0, 0], cfg())
    paid = run_backtest(bars, [0, 1, 0, 0], BacktestConfig(
        initial_equity=1000.0,
        cost_model=CostModel(taker_fee_bps=4.0, slippage_bps=1.0),
        risk=RiskConfig(),
    ))
    assert paid.trades[0].pnl < free.trades[0].pnl
    assert paid.trades[0].fees > 0
