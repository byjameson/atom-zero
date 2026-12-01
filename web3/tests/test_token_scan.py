"""Token scan: security gate and OHLCV path (network mocked)."""
from __future__ import annotations

from dexresearch.ohlcv import Candle
from dexresearch.security import TokenSecurity
from dexresearch.token_scan import (scan_token, validate_pool,
                                    walkforward_pool)
from dexresearch.trailing import TrailingConfig
from dexresearch.trending import TrendingPool


def pool() -> TrendingPool:
    return TrendingPool("TEST / USDT", "0x" + "a" * 40, "pancake", "TEST",
                        "0x" + "b" * 40, "USDT", 1.0, 2_000_000, 500_000,
                        10, 10, 10, 30, 1000, 900, 10_000_000)


def safe() -> TokenSecurity:
    return TokenSecurity("0x" + "b" * 40, False, False, True, False, False,
                         0, 0, 1000, 2)


def candles() -> list[Candle]:
    closes = [100.0] * 9 + [102.0] + [103.0 + i for i in range(12)] + [112 - i for i in range(8)]
    return [Candle(i * 3600_000, c, c * 1.01, c * 0.99, c, 1.0)
            for i, c in enumerate(closes)]


def test_scan_safe_token_runs_backtest(monkeypatch) -> None:
    monkeypatch.setattr("dexresearch.token_scan.fetch_token_security",
                        lambda *a, **k: safe())
    monkeypatch.setattr("dexresearch.token_scan.fetch_ohlcv",
                        lambda *a, **k: candles())
    scan = scan_token(pool(), TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, split=0.1,
        fee_bps=0, slippage_bps=0), min_trades=1, min_profit_factor=0.0,
        max_drawdown_pct=100)
    assert scan.security_ok
    assert not scan.error
    assert "return_pct" in scan.metrics


def test_scan_token_uses_infinity_bars(monkeypatch) -> None:
    infinity_pool = TrendingPool(
        "FIGHT / USDT", "0x" + "4" * 64, "pancakeswap-infinity-clmm",
        "FIGHT", "0x" + "b" * 40, "USDT", 1.0, 2_000_000, 500_000,
        10, 10, 10, 30, 1000, 900, 10_000_000,
        quote_address="0x" + "c" * 40)
    monkeypatch.setattr("dexresearch.token_scan.fetch_token_security",
                        lambda *a, **k: safe())
    monkeypatch.setattr("dexresearch.token_scan.infinity_bars",
                        lambda *a, **k: candles())
    scan = scan_token(infinity_pool, TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, split=0.1,
        fee_bps=0, slippage_bps=0), min_trades=1, min_profit_factor=0.0,
        max_drawdown_pct=100, bar_seconds=10)
    assert not scan.error
    assert scan.metrics["bar_source"] == "onchain-infinity"
    assert scan.metrics["bar_seconds"] == 10


def test_scan_rejects_risky_token(monkeypatch) -> None:
    risky = TokenSecurity("0x" + "b" * 40, True, False, True, False, False,
                          0, 0, 1000, 2)
    monkeypatch.setattr("dexresearch.token_scan.fetch_token_security",
                        lambda *a, **k: risky)
    scan = scan_token(pool(), TrailingConfig())
    assert scan.security_ok is False
    assert "honeypot" in scan.security_reasons
    assert scan.metrics == {}


def test_validate_pool_multiple_splits(monkeypatch) -> None:
    monkeypatch.setattr("dexresearch.token_scan.fetch_ohlcv",
                        lambda *a, **k: candles())
    result = validate_pool("0xpool", TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, fee_bps=0,
        slippage_bps=0), splits=(0.5, 0.6, 0.7, 0.8))
    assert len(result.splits) == 4
    assert result.total_trades >= 0
    assert 0.0 <= result.worst_drawdown_pct <= 100.0


def test_walkforward_pool_windows(monkeypatch) -> None:
    monkeypatch.setattr("dexresearch.token_scan.fetch_ohlcv",
                        lambda *a, **k: candles())
    result = walkforward_pool("0xpool", TrailingConfig(
        lookback=2, trail_pct=5, hard_stop_pct=10, fee_bps=0,
        slippage_bps=0), test_bars=10, step_bars=10, limit=30)
    assert len(result.windows) >= 2
    assert result.total_trades >= 0
    assert 0.0 <= result.worst_drawdown_pct <= 100.0
