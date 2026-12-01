"""Adaptive out-of-sample selection for the 10s strategy grid."""
from __future__ import annotations

import pytest

from dexresearch.adaptive import (default_grid, run_adaptive)
from dexresearch.ohlcv import Candle


def candles() -> list[Candle]:
    closes = [100 + i * 0.2 for i in range(120)]
    closes += [124 - i * 0.2 for i in range(80)]
    return [Candle(i * 10_000, c, c * 1.003, c * 0.997, c, 1.0)
            for i, c in enumerate(closes)]


def test_default_grid_is_nonempty_and_unique() -> None:
    grid = default_grid()
    assert len(grid) == 48
    assert len({(c.entry_mode, c.lookback, c.trail_pct, c.hard_stop_pct,
                 c.dip_pct) for c in grid}) == len(grid)


def test_adaptive_walkforward_produces_folds() -> None:
    result = run_adaptive("TEST", candles(), train_bars=60, test_bars=30,
                          step_bars=30, fee_bps=0, slippage_bps=0)
    assert len(result.folds) == 4
    assert result.total_test_trades >= 0
    assert result.median_test_return_pct == result.median_test_return_pct
    for fold in result.folds:
        assert fold.test_end_ts > fold.test_start_ts
        assert fold.chosen


def test_adaptive_rejects_short_history() -> None:
    with pytest.raises(ValueError):
        run_adaptive("TEST", candles()[:50], train_bars=60, test_bars=30)
