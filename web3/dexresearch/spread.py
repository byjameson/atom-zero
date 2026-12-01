"""Cross-venue same-token spread research on collected price bars.

Compares two pools for the same base/quote pair on the same timestamps. This is
read-only research; no wallet, signing or order code.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass

from .ohlcv import Candle


@dataclass(frozen=True)
class SpreadPoint:
    ts: int
    price_a: float
    price_b: float
    spread_pct: float


@dataclass
class SpreadResult:
    bars_a: int
    bars_b: int
    common_bars: int
    mean_spread_pct: float
    median_spread_pct: float
    max_abs_spread_pct: float
    positive_count: int
    best: SpreadPoint | None
    fee_a_bps: float
    fee_b_bps: float
    slippage_bps: float
    net_edge_bps: float
    passed: bool
    points: list[SpreadPoint]


def align_bars(a: list[Candle], b: list[Candle]) -> list[tuple[int, float, float]]:
    left = {bar.ts: bar.close for bar in a}
    right = {bar.ts: bar.close for bar in b}
    common = sorted(set(left) & set(right))
    rows = []
    for ts in common:
        pa, pb = left[ts], right[ts]
        if pa > 0 and pb > 0:
            rows.append((ts, pa, pb))
    return rows


def spread_result(a: list[Candle], b: list[Candle], *,
                  fee_a_bps: float = 10.0, fee_b_bps: float = 10.0,
                  slippage_bps: float = 10.0) -> SpreadResult:
    rows = align_bars(a, b)
    points: list[SpreadPoint] = []
    for ts, pa, pb in rows:
        spread = (pb / pa - 1.0) * 100.0
        points.append(SpreadPoint(ts, pa, pb, round(spread, 6)))
    spreads = [point.spread_pct for point in points]
    costs_bps = fee_a_bps + fee_b_bps + 2.0 * slippage_bps
    gross_bps = (max(spreads) * 100.0) if spreads else 0.0
    best = max(points, key=lambda point: point.spread_pct) if points else None
    return SpreadResult(
        bars_a=len(a), bars_b=len(b), common_bars=len(points),
        mean_spread_pct=round(statistics.mean(spreads), 6) if spreads else 0.0,
        median_spread_pct=(round(statistics.median(spreads), 6)
                           if spreads else 0.0),
        max_abs_spread_pct=round(max((abs(value) for value in spreads),
                                    default=0.0), 6),
        positive_count=sum(1 for value in spreads if value > 0),
        best=best,
        fee_a_bps=fee_a_bps, fee_b_bps=fee_b_bps,
        slippage_bps=slippage_bps,
        net_edge_bps=round(gross_bps - costs_bps, 4),
        passed=bool(points) and gross_bps > costs_bps,
        points=points,
    )
