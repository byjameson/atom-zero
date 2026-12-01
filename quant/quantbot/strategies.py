"""Small research strategies; signals are computed at bar close only.

A signal at index ``i`` is executed at the open of bar ``i+1`` by the
backtester, so the strategies never see the bar they trade on.
"""
from __future__ import annotations

import math
import statistics

from .types import Bar


def breakout_signals(bars: list[Bar], lookback: int = 20) -> list[int]:
    """Donchian breakout; emit only on the bar that crosses the channel."""
    if lookback < 2:
        raise ValueError("lookback must be >= 2")
    signals = [0] * len(bars)
    for i in range(lookback, len(bars)):
        prior = bars[i - lookback:i]
        prior_high = max(bar.high for bar in prior)
        prior_low = min(bar.low for bar in prior)
        previous_close = bars[i - 1].close
        close = bars[i].close
        if close > prior_high and previous_close <= prior_high:
            signals[i] = 1
        elif close < prior_low and previous_close >= prior_low:
            signals[i] = -1
    return signals


def mean_reversion_signals(bars: list[Bar], window: int = 20,
                           entry_z: float = 2.0,
                           exit_z: float = 0.5) -> list[int]:
    """Z-score mean reversion against the prior ``window`` closes."""
    if window < 3:
        raise ValueError("window must be >= 3")
    if entry_z <= 0 or exit_z < 0 or exit_z >= entry_z:
        raise ValueError("require 0 <= exit_z < entry_z")
    signals = [0] * len(bars)
    for i in range(window, len(bars)):
        closes = [bar.close for bar in bars[i - window:i]]
        mean = statistics.mean(closes)
        std = statistics.pstdev(closes)
        if std == 0 or not math.isfinite(std):
            continue
        z = (bars[i].close - mean) / std
        if z <= -entry_z:
            signals[i] = 1
        elif z >= entry_z:
            signals[i] = -1
        elif abs(z) <= exit_z:
            signals[i] = 0
        else:
            signals[i] = 0
    return signals


STRATEGIES = {
    "breakout": breakout_signals,
    "mean_reversion": mean_reversion_signals,
}


def make_signals(name: str, bars: list[Bar], **params) -> list[int]:
    if name not in STRATEGIES:
        raise ValueError(f"unknown strategy: {name}; choose {sorted(STRATEGIES)}")
    return STRATEGIES[name](bars, **params)
