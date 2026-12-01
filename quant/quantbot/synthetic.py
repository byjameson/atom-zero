"""Deterministic synthetic OHLCV for tests and offline demos."""
from __future__ import annotations

import math
import random

from .types import Bar


def make_synthetic_bars(n: int = 1000, seed: int = 7,
                        interval_ms: int = 5 * 60 * 1000,
                        start_price: float = 100.0) -> list[Bar]:
    if n < 2:
        raise ValueError("n must be >= 2")
    rng = random.Random(seed)
    price = start_price
    bars: list[Bar] = []
    ts = 1_700_000_000_000
    for i in range(n):
        # A slow cycle plus noise gives both trend and mean-reversion phases.
        drift = 0.00035 * math.sin(i / 40.0) + rng.gauss(0, 0.0008)
        open_price = price
        close = max(0.01, open_price * (1.0 + drift))
        spread = abs(close - open_price) + open_price * rng.uniform(0.0005, 0.002)
        high = max(open_price, close) + spread * rng.uniform(0.2, 1.0)
        low = min(open_price, close) - spread * rng.uniform(0.2, 1.0)
        bars.append(Bar(ts=ts + i * interval_ms, open=open_price,
                        high=high, low=max(0.01, low), close=close,
                        volume=rng.uniform(10, 1000)))
        price = close
    return bars
