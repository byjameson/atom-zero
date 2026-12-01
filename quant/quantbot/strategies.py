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


def _ema(values: list[float], period: int) -> list[float]:
    if period < 1:
        raise ValueError("EMA period must be >= 1")
    alpha = 2.0 / (period + 1.0)
    out = [values[0]]
    for value in values[1:]:
        out.append(alpha * value + (1.0 - alpha) * out[-1])
    return out


def _atr(bars: list[Bar], period: int) -> list[float]:
    if period < 1:
        raise ValueError("ATR period must be >= 1")
    true_ranges = []
    previous_close = bars[0].close
    for bar in bars:
        true_ranges.append(max(
            bar.high - bar.low,
            abs(bar.high - previous_close),
            abs(bar.low - previous_close),
        ))
        previous_close = bar.close
    out = []
    running = 0.0
    for i, value in enumerate(true_ranges):
        running += value
        if i >= period:
            running -= true_ranges[i - period]
        out.append(running / min(i + 1, period))
    return out


def filtered_breakout_signals(bars: list[Bar], lookback: int = 20,
                              trend_window: int = 200,
                              atr_window: int = 14,
                              min_atr_pct: float = 0.001) -> list[int]:
    """Breakout only with the slow trend and a minimum volatility.

    The filter is deliberately simple and pre-registered; it is not optimized
    on the test window. ATR is a simple rolling mean of true range.
    """
    if lookback < 2 or trend_window < 2 or atr_window < 1:
        raise ValueError("invalid window")
    closes = [bar.close for bar in bars]
    ema = _ema(closes, trend_window)
    atr = _atr(bars, atr_window)
    signals = [0] * len(bars)
    start = max(lookback, trend_window, atr_window) + 1
    for i in range(start, len(bars)):
        prior = bars[i - lookback:i]
        prior_high = max(bar.high for bar in prior)
        prior_low = min(bar.low for bar in prior)
        previous_close = bars[i - 1].close
        close = bars[i].close
        atr_pct = atr[i] / close if close > 0 else 0.0
        if atr_pct < min_atr_pct:
            continue
        if (close > prior_high and previous_close <= prior_high
                and close > ema[i]):
            signals[i] = 1
        elif (close < prior_low and previous_close >= prior_low
              and close < ema[i]):
            signals[i] = -1
    return signals


def funding_filtered_signals(bars: list[Bar], funding_events: list[dict],
                             lookback: int = 20, trend_window: int = 200,
                             atr_window: int = 14,
                             min_atr_pct: float = 0.001,
                             funding_threshold: float = 0.0001) -> list[int]:
    """Filtered breakout with a funding-crowding overlay.

    Longs are skipped when the latest funding rate is above ``+threshold``
    (longs crowded); shorts are skipped when it is below ``-threshold``. The
    rate is the last event at or before the bar, never a future event.
    """
    signals = filtered_breakout_signals(
        bars, lookback=lookback, trend_window=trend_window,
        atr_window=atr_window, min_atr_pct=min_atr_pct)
    if not funding_events:
        return signals
    events = sorted(funding_events, key=lambda event: int(event["ts"]))
    index = 0
    latest = 0.0
    for i, bar in enumerate(bars):
        while index < len(events) and int(events[index]["ts"]) <= bar.ts:
            latest = float(events[index]["rate"])
            index += 1
        if signals[i] == 1 and latest > funding_threshold:
            signals[i] = 0
        elif signals[i] == -1 and latest < -funding_threshold:
            signals[i] = 0
    return signals


STRATEGIES = {
    "breakout": breakout_signals,
    "mean_reversion": mean_reversion_signals,
    "filtered_breakout": filtered_breakout_signals,
    "funding_breakout": funding_filtered_signals,
}


def make_signals(name: str, bars: list[Bar], funding_events: list[dict] | None = None,
                 **params) -> list[int]:
    if name not in STRATEGIES:
        raise ValueError(f"unknown strategy: {name}; choose {sorted(STRATEGIES)}")
    if name == "funding_breakout":
        return funding_filtered_signals(bars, funding_events or [], **params)
    return STRATEGIES[name](bars, **params)
