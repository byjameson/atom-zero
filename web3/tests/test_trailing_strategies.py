"""Entry-mode signals for the trailing research backtest."""
from __future__ import annotations

import pytest

from dexresearch.ohlcv import Candle
from dexresearch.trailing import (ENTRY_MODES, TrailingConfig,
                                  _entry_signal, run_trailing)


def candles(closes: list[float], volumes: list[float] | None = None) -> list[Candle]:
    volumes = volumes or [1.0] * len(closes)
    return [Candle(i * 3600_000, close, close * 1.01, close * 0.99, close,
                   volume)
            for i, (close, volume) in enumerate(zip(closes, volumes))]


def test_entry_modes_are_declared() -> None:
    assert ENTRY_MODES == {"breakout", "momentum", "mean_reversion"}


def test_breakout_and_momentum_fire_in_uptrend() -> None:
    bars = candles([100, 101, 102, 104, 106])
    breakout = TrailingConfig(lookback=3, entry_mode="breakout")
    momentum = TrailingConfig(lookback=3, entry_mode="momentum")
    assert _entry_signal(bars, 4, breakout)
    assert _entry_signal(bars, 4, momentum)


def test_mean_reversion_fires_after_a_dip() -> None:
    bars = candles([100, 100, 80, 81, 82])
    cfg = TrailingConfig(lookback=3, entry_mode="mean_reversion", dip_pct=5.0)
    assert _entry_signal(bars, 4, cfg)


def test_volume_filter_blocks_low_volume_signal() -> None:
    bars = candles([100, 101, 102, 104, 106], [10, 10, 10, 10, 1])
    cfg = TrailingConfig(lookback=3, entry_mode="breakout", volume_mult=1.5)
    assert not _entry_signal(bars, 4, cfg)


def test_trailing_rejects_unknown_entry_mode() -> None:
    bars = candles([100.0] * 30)
    with pytest.raises(ValueError):
        run_trailing(bars, TrailingConfig(entry_mode="magic"))


def test_momentum_backtest_runs() -> None:
    bars = candles([100 + i for i in range(60)] + [160 - i for i in range(20)])
    result = run_trailing(bars, TrailingConfig(
        lookback=3, split=0.5, trail_pct=10, hard_stop_pct=8,
        entry_mode="momentum", fee_bps=0, slippage_bps=0))
    assert result.trades
