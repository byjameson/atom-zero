"""Screen trending BSC tokens, enforce safety, then paper-backtest a trailing exit."""
from __future__ import annotations

from dataclasses import dataclass

from .ohlcv import fetch_ohlcv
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
               max_drawdown_pct: float = 10.0) -> TokenScan:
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
        candles = fetch_ohlcv(pool.address, timeframe=timeframe, limit=limit)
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


def scan_trending(top_n: int = 10,
                  min_liquidity_usd: float = 250_000,
                  min_volume_h24: float = 1_000_000,
                  min_age_days: float = 7.0,
                  cfg: TrailingConfig | None = None,
                  timeframe: str = "hour", limit: int = 1000,
                  min_trades: int = 3, min_profit_factor: float = 1.2,
                  max_drawdown_pct: float = 10.0) -> list[TokenScan]:
    pools = screen_pools(
        fetch_trending_bsc(),
        min_liquidity_usd=min_liquidity_usd,
        min_volume_h24=min_volume_h24,
        min_age_days=min_age_days)
    cfg = cfg or TrailingConfig()
    return [scan_token(pool, cfg, timeframe=timeframe, limit=limit,
                       min_trades=min_trades,
                       min_profit_factor=min_profit_factor,
                       max_drawdown_pct=max_drawdown_pct)
            for pool in pools[:top_n]]
