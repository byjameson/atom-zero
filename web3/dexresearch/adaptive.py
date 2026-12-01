"""Out-of-sample adaptive walk-forward for the 10-second strategy grid.

Each fold picks the best configuration on a training window, then applies that
exact configuration to the next, disjoint test window. This is stricter than
picking a winner on the whole history: it measures the selection process, not
just the best in-sample cell.

Research/paper only. No wallet, signing or live order code.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, replace

from .ohlcv import Candle
from .trailing import (TrailingConfig, run_trailing,
                       summarize_trailing)


@dataclass(frozen=True)
class AdaptiveFold:
    train_start_ts: int
    train_end_ts: int
    test_start_ts: int
    test_end_ts: int
    chosen: str
    train_return_pct: float
    test_return_pct: float
    test_trades: int


@dataclass
class AdaptiveResult:
    pool: str
    folds: list[AdaptiveFold]
    positive_folds: int
    median_test_return_pct: float
    mean_test_return_pct: float
    total_test_trades: int
    passed: bool


def default_grid() -> list[TrailingConfig]:
    grid = []
    for lookback in (5, 10, 20):
        for trail in (0.5, 1.0):
            for hard in (0.3, 0.5):
                for mode in ("breakout", "momentum"):
                    grid.append(TrailingConfig(
                        lookback=lookback, trail_pct=trail,
                        hard_stop_pct=hard, entry_mode=mode))
                for dip in (0.1, 0.3):
                    grid.append(TrailingConfig(
                        lookback=lookback, trail_pct=trail,
                        hard_stop_pct=hard, entry_mode="mean_reversion",
                        dip_pct=dip))
    return grid


def _label(cfg: TrailingConfig) -> str:
    return (f"{cfg.entry_mode}:lb{cfg.lookback}:trail{cfg.trail_pct}:"
            f"hard{cfg.hard_stop_pct}:dip{cfg.dip_pct}")


def _score(metrics: dict) -> float:
    if metrics.get("trades", 0) < 1:
        return -1e9
    pf = metrics.get("profit_factor")
    pf = min(float(pf), 5.0) if isinstance(pf, (int, float)) else 1.0
    return float(metrics.get("return_pct", 0.0)) * max(0.0, pf)


def run_adaptive(pool: str, candles: list[Candle],
                 grid: list[TrailingConfig] | None = None, *,
                 train_bars: int = 60, test_bars: int = 30,
                 step_bars: int = 30, fee_bps: float = 10.0,
                 slippage_bps: float = 10.0,
                 min_trades: int = 1) -> AdaptiveResult:
    if train_bars < 25 or test_bars < 20:
        raise ValueError("windows are too short")
    if len(candles) < train_bars + test_bars:
        raise ValueError("not enough candles for adaptive walk-forward")
    grid = grid or default_grid()
    folds: list[AdaptiveFold] = []
    for start in range(0, len(candles) - train_bars - test_bars + 1,
                       step_bars):
        train = candles[start:start + train_bars]
        test = candles[start + train_bars:start + train_bars + test_bars]
        best = None
        for cfg in grid:
            candidate = replace(cfg, fee_bps=fee_bps,
                                slippage_bps=slippage_bps, split=0.1)
            try:
                metrics = summarize_trailing(run_trailing(train, candidate))
            except ValueError:
                continue
            if metrics.get("trades", 0) < min_trades:
                continue
            score = _score(metrics)
            if best is None or score > best[0]:
                best = (score, candidate, metrics)
        if best is None:
            continue
        test_cfg = replace(best[1], split=0.1)
        try:
            test_metrics = summarize_trailing(run_trailing(test, test_cfg))
        except ValueError:
            continue
        folds.append(AdaptiveFold(
            train_start_ts=train[0].ts, train_end_ts=train[-1].ts,
            test_start_ts=test[0].ts, test_end_ts=test[-1].ts,
            chosen=_label(best[1]),
            train_return_pct=round(best[2]["return_pct"], 4),
            test_return_pct=round(test_metrics["return_pct"], 4),
            test_trades=int(test_metrics["trades"]),
        ))
    returns = [fold.test_return_pct for fold in folds]
    positive = sum(1 for value in returns if value > 0)
    median = statistics.median(returns) if returns else 0.0
    mean = statistics.mean(returns) if returns else 0.0
    trades = sum(fold.test_trades for fold in folds)
    passed = (len(folds) >= 3 and positive / len(folds) >= 0.6
              and median > 0 and trades >= 5)
    return AdaptiveResult(pool, folds, positive, round(median, 4),
                          round(mean, 4), trades, passed)
