"""Screen trending BSC tokens, enforce safety, then paper-backtest a trailing exit."""
from __future__ import annotations

import statistics
from dataclasses import dataclass, replace

from .ohlcv import fetch_ohlcv, fetch_ohlcv_history
from .security import fetch_token_security, risk_reasons
from .trailing import TrailingConfig, run_trailing, summarize_trailing
from .trending import TrendingPool, fetch_trending_bsc, screen_pools


@dataclass
class TokenScan:
    pool: TrendingPool
    security_ok: bool
    security_reasons: list[str]
    metrics: dict
    passed: bool
    error: str = ""


def scan_token(pool: TrendingPool, cfg: TrailingConfig,
               timeframe: str = "hour", limit: int = 1000,
               min_trades: int = 3, min_profit_factor: float = 1.2,
               max_drawdown_pct: float = 10.0,
               pages: int = 1) -> TokenScan:
    if not pool.base_address.startswith("0x") or len(pool.base_address) != 42:
        return TokenScan(pool, False, ["invalid_base_address"], {}, False,
                         "base address is not EVM")
    if not pool.address:
        return TokenScan(pool, False, ["missing_pool_address"], {}, False,
                         "pool address is empty")
    try:
        token = fetch_token_security(pool.base_address, chain_id=56)
    except Exception as exc:
        return TokenScan(pool, False, [], {}, False,
                         f"security: {type(exc).__name__}: {str(exc)[:100]}")
    reasons = risk_reasons(token)
    if reasons:
        return TokenScan(pool, False, reasons, {}, False)
    try:
        candles = (fetch_ohlcv(pool.address, timeframe=timeframe, limit=limit)
                   if pages <= 1 else
                   fetch_ohlcv_history(pool.address, timeframe=timeframe,
                                       pages=pages, limit=limit))
        result = run_trailing(candles, cfg)
        metrics = summarize_trailing(result)
    except Exception as exc:
        return TokenScan(pool, True, [], {}, False,
                         f"ohlcv/backtest: {type(exc).__name__}: {str(exc)[:100]}")
    passed = (
        metrics["trades"] >= min_trades
        and metrics["return_pct"] > 0
        and metrics["profit_factor"] is not None
        and metrics["profit_factor"] >= min_profit_factor
        and metrics["max_drawdown_pct"] <= max_drawdown_pct
    )
    return TokenScan(pool, True, [], metrics, passed)


def scan_pools(pools: list[TrendingPool], cfg: TrailingConfig,
               top_n: int = 10, timeframe: str = "hour", limit: int = 1000,
               min_trades: int = 3, min_profit_factor: float = 1.2,
               max_drawdown_pct: float = 10.0,
               pages: int = 1) -> list[TokenScan]:
    return [scan_token(pool, cfg, timeframe=timeframe, limit=limit,
                       min_trades=min_trades,
                       min_profit_factor=min_profit_factor,
                       max_drawdown_pct=max_drawdown_pct, pages=pages)
            for pool in pools[:top_n]]


def scan_trending(top_n: int = 10,
                  min_liquidity_usd: float = 250_000,
                  min_volume_h24: float = 1_000_000,
                  min_age_days: float = 7.0,
                  cfg: TrailingConfig | None = None,
                  timeframe: str = "hour", limit: int = 1000,
                  min_trades: int = 3, min_profit_factor: float = 1.2,
                  max_drawdown_pct: float = 10.0,
                  pages: int = 1,
                  duration: str = "24h") -> list[TokenScan]:
    pools = screen_pools(
        fetch_trending_bsc(duration=duration),
        min_liquidity_usd=min_liquidity_usd,
        min_volume_h24=min_volume_h24,
        min_age_days=min_age_days)
    cfg = cfg or TrailingConfig()
    return scan_pools(pools, cfg, top_n=top_n, timeframe=timeframe,
                      limit=limit, min_trades=min_trades,
                      min_profit_factor=min_profit_factor,
                      max_drawdown_pct=max_drawdown_pct, pages=pages)


@dataclass
class WalkForwardResult:
    pool: str
    windows: list[dict]
    positive_windows: int
    total_trades: int
    median_return_pct: float
    worst_drawdown_pct: float
    passed: bool


def walkforward_pool(pool: str, cfg: TrailingConfig,
                     test_bars: int = 250, step_bars: int = 250,
                     timeframe: str = "hour",
                     limit: int = 1000, pages: int = 1) -> WalkForwardResult:
    candles = (fetch_ohlcv(pool, timeframe=timeframe, limit=limit)
               if pages <= 1 else
               fetch_ohlcv_history(pool, timeframe=timeframe, pages=pages,
                                   limit=limit))
    if len(candles) < test_bars + 10:
        raise ValueError("not enough candles for walk-forward")
    windows = []
    for start in range(0, len(candles) - test_bars + 1, step_bars):
        window = candles[start:start + test_bars]
        result = run_trailing(window, replace(cfg, split=0.1))
        metrics = summarize_trailing(result)
        windows.append({"start_ts": window[0].ts, "end_ts": window[-1].ts,
                        **metrics})
    returns = [window["return_pct"] for window in windows]
    positive = sum(1 for value in returns if value > 0)
    total_trades = sum(window["trades"] for window in windows)
    median_return = statistics.median(returns) if returns else 0.0
    worst_dd = max((window["max_drawdown_pct"] for window in windows),
                   default=0.0)
    passed = (len(windows) >= 3 and positive / len(windows) >= 0.6
              and total_trades >= 10 and median_return > 0
              and worst_dd <= 15.0)
    return WalkForwardResult(pool, windows, positive, total_trades,
                             round(median_return, 4), round(worst_dd, 4),
                             passed)


@dataclass
class ValidationResult:
    pool: str
    splits: list[dict]
    positive_splits: int
    total_trades: int
    median_return_pct: float
    worst_drawdown_pct: float
    passed: bool


def validate_pool(pool: str, cfg: TrailingConfig,
                  splits: tuple[float, ...] = (0.5, 0.6, 0.7, 0.8),
                  timeframe: str = "hour", limit: int = 1000,
                  pages: int = 1) -> ValidationResult:
    candles = (fetch_ohlcv(pool, timeframe=timeframe, limit=limit)
               if pages <= 1 else
               fetch_ohlcv_history(pool, timeframe=timeframe, pages=pages,
                                   limit=limit))
    reports = []
    for split in splits:
        result = run_trailing(candles, replace(cfg, split=split))
        metrics = summarize_trailing(result)
        reports.append({"split": split, **metrics})
    returns = [report["return_pct"] for report in reports]
    positive = sum(1 for value in returns if value > 0)
    total_trades = sum(report["trades"] for report in reports)
    median_return = statistics.median(returns) if returns else 0.0
    worst_dd = max((report["max_drawdown_pct"] for report in reports),
                   default=0.0)
    passed = (positive >= 3 and total_trades >= 5 and median_return > 0
              and worst_dd <= 20.0)
    return ValidationResult(pool, reports, positive, total_trades,
                            round(median_return, 4), round(worst_dd, 4),
                            passed)
