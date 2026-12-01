"""OHLCV pagination merges pages without duplicates."""
from __future__ import annotations

from dexresearch.ohlcv import Candle, fetch_ohlcv_history


def candle(ts: int) -> Candle:
    return Candle(ts, 1.0, 1.0, 1.0, 1.0, 1.0)


def test_history_merges_pages(monkeypatch) -> None:
    calls = []

    def fake(pool, timeframe="hour", limit=1000, network="bsc",
             before_timestamp=None):
        calls.append(before_timestamp)
        if before_timestamp is None:
            return [candle(3), candle(4), candle(5)]
        return [candle(1), candle(2)]

    monkeypatch.setattr("dexresearch.ohlcv.fetch_ohlcv", fake)
    result = fetch_ohlcv_history("0xpool", pages=2)
    assert [item.ts for item in result] == [1, 2, 3, 4, 5]
    assert calls == [None, 2]
