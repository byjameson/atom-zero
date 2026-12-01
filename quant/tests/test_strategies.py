"""Strategy filters: breakout direction, trend and volatility gates."""
from __future__ import annotations

import pytest

from quantbot.strategies import (breakout_signals, filtered_breakout_signals,
                                 funding_filtered_signals, make_signals,
                                 mean_reversion_signals)
from quantbot.types import Bar


def make_bars(closes: list[float], spread: float = 0.01) -> list[Bar]:
    return [Bar(ts=1_700_000_000_000 + i * 60_000, open=close,
                high=close * (1 + spread), low=close * (1 - spread),
                close=close)
            for i, close in enumerate(closes)]


def test_breakout_emits_only_on_cross() -> None:
    closes = [100.0] * 25
    closes[22] = 102.0
    signals = breakout_signals(make_bars(closes), lookback=10)
    assert signals[22] == 1
    assert signals[23] == 0


def test_filtered_breakout_needs_trend_and_volatility() -> None:
    closes = [100.0 + i * 0.1 for i in range(300)]
    closes[280] = closes[279] * 1.03
    bars = make_bars(closes, spread=0.01)
    signals = filtered_breakout_signals(
        bars, lookback=20, trend_window=100, min_atr_pct=0.001)
    assert signals[280] == 1


def test_filtered_breakout_blocks_dead_volatility() -> None:
    closes = [100.0 + i * 0.1 for i in range(300)]
    closes[280] = closes[279] * 1.03
    bars = make_bars(closes, spread=0.00001)
    signals = filtered_breakout_signals(
        bars, lookback=20, trend_window=100, min_atr_pct=0.01)
    assert 1 not in signals


def test_filtered_breakout_blocks_counter_trend() -> None:
    closes = [200.0 - i * 0.1 for i in range(300)]
    closes[280] = closes[279] * 1.015
    bars = make_bars(closes, spread=0.01)
    signals = filtered_breakout_signals(
        bars, lookback=20, trend_window=100, min_atr_pct=0.001)
    assert 1 not in signals


def test_mean_reversion_emits_extreme_z() -> None:
    closes = [100.0] * 30
    closes[-1] = 90.0
    closes.append(90.0)
    signals = mean_reversion_signals(make_bars(closes), window=20,
                                     entry_z=1.5)
    assert signals[-1] == 1


def test_make_signals_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        make_signals("nope", [])


def test_funding_blocks_crowded_long() -> None:
    closes = [100.0 + i * 0.1 for i in range(300)]
    closes[280] = closes[279] * 1.03
    bars = make_bars(closes, spread=0.01)
    events = [{"ts": bars[0].ts, "rate": 0.001}]
    signals = funding_filtered_signals(
        bars, events, lookback=20, trend_window=100, min_atr_pct=0.001,
        funding_threshold=0.0001)
    assert 1 not in signals


def test_funding_blocks_crowded_short() -> None:
    closes = [200.0 - i * 0.1 for i in range(300)]
    closes[280] = closes[279] * 0.985
    bars = make_bars(closes, spread=0.01)
    events = [{"ts": bars[0].ts, "rate": -0.001}]
    signals = funding_filtered_signals(
        bars, events, lookback=20, trend_window=100, min_atr_pct=0.001,
        funding_threshold=0.0001)
    assert -1 not in signals
