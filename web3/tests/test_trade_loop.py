"""Trade loop: watchlist, config and validation bookkeeping."""
from __future__ import annotations

import json

from dexresearch import trade_loop
from dexresearch.ohlcv import Candle


def test_load_watchlist_and_slug(tmp_path) -> None:
    path = tmp_path / "watchlist.json"
    path.write_text(json.dumps({"pools": [{"pool": "0x" + "a" * 40}]}),
                    encoding="utf-8")
    pools = trade_loop.load_watchlist(path)
    assert pools[0]["pool"] == "0x" + "a" * 40
    assert trade_loop.slug("0x" + "a" * 40) == "a" * 20


def test_config_for_uses_pool_overrides() -> None:
    cfg = trade_loop.config_for({
        "lookback": 7, "trail_pct": 0.4, "hard_stop_pct": 0.25,
        "fee_bps": 5, "slippage_bps": 10, "entry_mode": "momentum"})
    assert cfg.lookback == 7
    assert cfg.trail_pct == 0.4
    assert cfg.fee_bps == 5
    assert cfg.entry_mode == "momentum"


def candles() -> list[Candle]:
    closes = [100.0] * 20 + [100 + i for i in range(30)] + [130 - i for i in range(10)]
    return [Candle(i * 10_000, c, c * 1.002, c * 0.998, c, 1.0)
            for i, c in enumerate(closes)]


def test_validate_marks_collecting_then_validates() -> None:
    registry = {"candidates": {}}
    item = {"pool": "0x" + "b" * 40, "name": "TEST / USDT",
            "base_address": "0x" + "c" * 40, "security_ok": True}
    short = trade_loop.validate(item, candles()[:20], registry,
                                bar_seconds=10, test_bars=50,
                                step_bars=10)
    assert short["status"] == "collecting"

    entry = trade_loop.validate(item, candles(), registry,
                                bar_seconds=10, test_bars=30,
                                step_bars=10)
    assert entry["status"] in {"paper", "rejected", "watch"}
    assert entry["bar_seconds"] == 10
    assert "validation" in entry
