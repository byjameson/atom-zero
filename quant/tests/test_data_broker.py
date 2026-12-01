"""Broker safety guards and Binance public-data parsing."""
from __future__ import annotations

import pytest

from quantbot.binance import parse_kline
from quantbot.broker import (BinanceFuturesBroker, DryRunBroker,
                             OrderRequest)
from quantbot.synthetic import make_synthetic_bars
from quantbot.types import Bar


def test_parse_kline() -> None:
    bar = parse_kline([1_700_000_000_000, "100.0", "101.0", "99.0",
                       "100.5", "123.4"])
    assert bar == Bar(ts=1_700_000_000_000, open=100.0, high=101.0,
                      low=99.0, close=100.5, volume=123.4)


def test_parse_kline_rejects_short_row() -> None:
    with pytest.raises(ValueError):
        parse_kline([1, 2, 3])


def test_dry_run_broker_tracks_position() -> None:
    broker = DryRunBroker()
    broker.market_order(OrderRequest("BTCUSDT", "BUY", 0.01))
    broker.market_order(OrderRequest("BTCUSDT", "BUY", 0.02))
    broker.market_order(OrderRequest("BTCUSDT", "SELL", 0.01))
    assert broker.state.positions["BTCUSDT"] == pytest.approx(0.02)
    assert len(broker.state.orders) == 3


def test_live_broker_is_blocked_by_default(monkeypatch) -> None:
    monkeypatch.delenv("QUANT_ALLOW_LIVE", raising=False)
    with pytest.raises(RuntimeError):
        BinanceFuturesBroker("key", "secret", testnet=False)


def test_synthetic_bars_are_valid_and_ordered() -> None:
    bars = make_synthetic_bars(n=100, seed=3)
    assert len(bars) == 100
    assert all(bar.valid() for bar in bars)
    assert all(bars[i].ts < bars[i + 1].ts for i in range(len(bars) - 1))
