"""Read-only GeckoTerminal OHLCV fetch for a BSC pool."""
from __future__ import annotations

import json
from dataclasses import dataclass

from .http import get_json

OHLCV = "https://api.geckoterminal.com/api/v2/networks/{network}/pools/{pool}/ohlcv/{timeframe}"


@dataclass(frozen=True)
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


def parse_ohlcv(rows: list[list]) -> list[Candle]:
    candles = [
        Candle(ts=int(row[0]), open=float(row[1]), high=float(row[2]),
               low=float(row[3]), close=float(row[4]), volume=float(row[5]))
        for row in rows
    ]
    return sorted(candles, key=lambda candle: candle.ts)


def fetch_ohlcv(pool: str, timeframe: str = "hour", limit: int = 1000,
                network: str = "bsc", timeout: float = 20.0,
                before_timestamp: int | None = None) -> list[Candle]:
    if limit < 2 or limit > 1000:
        raise ValueError("limit must be in [2, 1000]")
    url = OHLCV.format(network=network, pool=pool, timeframe=timeframe)
    url += f"?limit={limit}"
    if before_timestamp is not None:
        url += f"&before_timestamp={int(before_timestamp)}"
    data = get_json(url, headers={"Accept": "application/json"},
                    timeout=timeout)
    rows = (data.get("data", {}).get("attributes", {})
            .get("ohlcv_list", []))
    if not rows:
        raise RuntimeError("GeckoTerminal returned no OHLCV")
    return parse_ohlcv(rows)


def fetch_ohlcv_history(pool: str, timeframe: str = "hour",
                        pages: int = 3, limit: int = 1000,
                        network: str = "bsc") -> list[Candle]:
    if pages < 1:
        raise ValueError("pages must be >= 1")
    merged: dict[int, Candle] = {}
    before = None
    for _ in range(pages):
        try:
            batch = fetch_ohlcv(pool, timeframe=timeframe, limit=limit,
                                network=network, before_timestamp=before)
        except RuntimeError:
            break
        if not batch:
            break
        for candle in batch:
            merged[candle.ts] = candle
        next_before = min(candle.ts for candle in batch) - 1
        if before is not None and next_before >= before:
            break
        before = next_before
    if not merged:
        raise RuntimeError("GeckoTerminal returned no OHLCV")
    return sorted(merged.values(), key=lambda candle: candle.ts)
