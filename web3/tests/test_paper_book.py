"""Persistent paper book state and idempotent candle updates."""
from __future__ import annotations

from dexresearch.ohlcv import Candle
from dexresearch.paper_book import PaperBook, update_pool


def candles() -> list[Candle]:
    closes = [100.0] * 9 + [102.0] + [103.0 + i for i in range(12)] + [112 - i for i in range(8)]
    return [Candle(i * 3600_000, c, c * 1.01, c * 0.99, c, 1.0)
            for i, c in enumerate(closes)]


def test_paper_book_updates_and_persists(tmp_path) -> None:
    path = tmp_path / "book.json"
    book = PaperBook(equity=1000, position_fraction=0.1)
    update_pool(book, "0xpool", "TEST", candles(), lookback=2,
                trail_pct=5, hard_stop_pct=10, fee_bps=0,
                slippage_bps=0)
    assert book.last_ts["0xpool"] == candles()[-1].ts
    assert book.equity != 1000 or book.trades or book.positions
    book.save(path)
    loaded = PaperBook.load(path)
    assert loaded.equity == book.equity
    assert loaded.last_ts == book.last_ts
    assert loaded.trades == book.trades


def test_replaying_same_candles_is_idempotent() -> None:
    book = PaperBook(equity=1000, position_fraction=0.1)
    update_pool(book, "0xpool", "TEST", candles(), lookback=2,
                trail_pct=5, hard_stop_pct=10, fee_bps=0,
                slippage_bps=0)
    trades = len(book.trades)
    equity = book.equity
    update_pool(book, "0xpool", "TEST", candles(), lookback=2,
                trail_pct=5, hard_stop_pct=10, fee_bps=0,
                slippage_bps=0)
    assert len(book.trades) == trades
    assert book.equity == equity
