"""Backtest metrics with explicit undefined values."""
from __future__ import annotations

import math
import statistics

from .types import Trade


def _round(value: float | None, digits: int = 6) -> float | None:
    return None if value is None else round(value, digits)


def max_drawdown(equity_curve: list[tuple[int, float]]) -> tuple[float, float]:
    """Return (max drawdown %, max drawdown absolute) from an equity curve."""
    if not equity_curve:
        return 0.0, 0.0
    peak = equity_curve[0][1]
    worst_pct = 0.0
    worst_abs = 0.0
    for _ts, equity in equity_curve:
        peak = max(peak, equity)
        if peak <= 0:
            continue
        dd_abs = peak - equity
        dd_pct = 100.0 * dd_abs / peak
        worst_abs = max(worst_abs, dd_abs)
        worst_pct = max(worst_pct, dd_pct)
    return worst_pct, worst_abs


def summarize(trades: list[Trade], equity_curve: list[tuple[int, float]],
              initial_equity: float) -> dict:
    pnls = [trade.pnl for trade in trades]
    wins = [pnl for pnl in pnls if pnl > 0]
    losses = [pnl for pnl in pnls if pnl < 0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = (gross_profit / gross_loss if gross_loss > 0 else None)
    returns = [trade.pnl_pct_equity / 100.0 for trade in trades]
    sharpe = None
    if len(returns) >= 2:
        std = statistics.pstdev(returns)
        if std > 0:
            sharpe = statistics.mean(returns) / std * math.sqrt(len(returns))
    dd_pct, dd_abs = max_drawdown(equity_curve)
    consecutive = 0
    worst_consecutive = 0
    for pnl in pnls:
        if pnl < 0:
            consecutive += 1
            worst_consecutive = max(worst_consecutive, consecutive)
        else:
            consecutive = 0
    final_equity = equity_curve[-1][1] if equity_curve else initial_equity
    return {
        "trades": len(trades),
        "long_trades": sum(1 for trade in trades if trade.side > 0),
        "short_trades": sum(1 for trade in trades if trade.side < 0),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": _round(len(wins) / len(trades)) if trades else 0.0,
        "net_pnl": _round(final_equity - initial_equity),
        "return_pct": _round(100.0 * (final_equity - initial_equity)
                             / initial_equity) if initial_equity else 0.0,
        "profit_factor": _round(profit_factor),
        "avg_trade": _round(statistics.mean(pnls)) if pnls else 0.0,
        "expectancy": _round(statistics.mean(pnls)) if pnls else 0.0,
        "trade_sharpe": _round(sharpe),
        "max_drawdown_pct": _round(dd_pct),
        "max_drawdown_abs": _round(dd_abs),
        "max_consecutive_losses": worst_consecutive,
        "fees": _round(sum(trade.fees for trade in trades)),
        "funding": _round(sum(trade.funding for trade in trades)),
        "avg_bars_held": _round(statistics.mean(
            [trade.bars_held for trade in trades])) if trades else 0.0,
        "final_equity": _round(final_equity),
    }
