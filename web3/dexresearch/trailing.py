"""Long-only breakout with a trailing stop; no fixed profit cap.

This is research on volatile BSC tokens. It models fees and adverse slippage,
enters on the next bar open, and lets winners run until the trailing stop is
hit. It is not a live execution path.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .ohlcv import Candle


@dataclass(frozen=True)
class TrailingConfig:
    initial_equity: float = 10_000.0
    position_fraction: float = 0.1
    lookback: int = 20
    trail_pct: float = 15.0
    hard_stop_pct: float = 10.0
    max_hold_bars: int = 0
    fee_bps: float = 50.0
    slippage_bps: float = 50.0
    split: float = 0.7
    entry_mode: str = "breakout"
    volume_mult: float = 0.0
    dip_pct: float = 5.0


ENTRY_MODES = frozenset({"breakout", "momentum", "mean_reversion"})


def _average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _entry_signal(bars: list[Candle], i: int, cfg: TrailingConfig) -> bool:
    """Signal on the completed bar, executed at the next open."""
    if i < cfg.lookback + 1 or i < 2:
        return False
    previous = bars[i - 1]
    if cfg.volume_mult > 0:
        volumes = [bar.volume for bar in bars[i - cfg.lookback:i]]
        if previous.volume < _average(volumes) * cfg.volume_mult:
            return False
    if cfg.entry_mode == "breakout":
        prior_high = max(item.high for item in bars[i - cfg.lookback - 1:i - 1])
        return previous.close > prior_high
    sma = _average([bar.close for bar in bars[i - cfg.lookback:i]])
    if cfg.entry_mode == "momentum":
        return previous.close > sma and previous.close > bars[i - 2].close
    if cfg.entry_mode == "mean_reversion":
        return (previous.close < sma * (1.0 - cfg.dip_pct / 100.0)
                and previous.close > bars[i - 2].close)
    raise ValueError(f"unknown entry_mode: {cfg.entry_mode}")


@dataclass
class TrailingTrade:
    entry_ts: int
    exit_ts: int
    entry_price: float
    exit_price: float
    qty: float
    pnl: float
    pnl_pct: float
    bars_held: int
    reason: str


@dataclass
class TrailingResult:
    initial_equity: float
    final_equity: float
    trades: list[TrailingTrade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)


def _fee(notional: float, cfg: TrailingConfig) -> float:
    return abs(notional) * cfg.fee_bps / 10_000.0


def run_trailing(candles: list[Candle],
                 cfg: TrailingConfig | None = None) -> TrailingResult:
    cfg = cfg or TrailingConfig()
    if len(candles) < cfg.lookback + 5:
        raise ValueError("not enough candles")
    if not (0 < cfg.split < 1):
        raise ValueError("split must be in (0, 1)")
    if cfg.entry_mode not in ENTRY_MODES:
        raise ValueError(f"unknown entry_mode: {cfg.entry_mode}")
    start = int(len(candles) * cfg.split)
    bars = candles[start:]
    equity = cfg.initial_equity
    position = None
    peak_close = 0.0
    trades: list[TrailingTrade] = []
    curve: list[float] = []
    for i in range(1, len(bars)):
        candle = bars[i]
        if position is None:
            if i < cfg.lookback + 1:
                curve.append(equity)
                continue
            if _entry_signal(bars, i, cfg):
                slip = cfg.slippage_bps / 10_000.0
                entry = candle.open * (1.0 + slip)
                notional = equity * cfg.position_fraction
                qty = notional / entry
                entry_fee = _fee(notional, cfg)
                equity -= entry_fee
                position = {"entry": entry, "qty": qty, "fee": entry_fee,
                            "index": i, "ts": candle.ts}
                peak_close = candle.close
        if position is not None:
            trail = peak_close * (1.0 - cfg.trail_pct / 100.0)
            hard = position["entry"] * (1.0 - cfg.hard_stop_pct / 100.0)
            stop = max(trail, hard)
            exit_price = None
            reason = ""
            if candle.low <= stop:
                exit_price = min(stop, candle.open)
                reason = "trailing" if trail >= hard else "hard"
            elif cfg.max_hold_bars and i - position["index"] >= cfg.max_hold_bars:
                exit_price = candle.close
                reason = "time"
            if exit_price is not None:
                slip = cfg.slippage_bps / 10_000.0
                exit_fill = exit_price * (1.0 - slip)
                exit_notional = abs(exit_fill * position["qty"])
                exit_fee = _fee(exit_notional, cfg)
                gross = (exit_fill - position["entry"]) * position["qty"]
                pnl = gross - exit_fee
                equity += pnl
                trades.append(TrailingTrade(
                    entry_ts=position["ts"], exit_ts=candle.ts,
                    entry_price=position["entry"], exit_price=exit_fill,
                    qty=position["qty"], pnl=pnl,
                    pnl_pct=100.0 * pnl / cfg.initial_equity,
                    bars_held=i - position["index"], reason=reason))
                position = None
                peak_close = 0.0
            else:
                peak_close = max(peak_close, candle.close)
        curve.append(equity)
    if position is not None:
        last = bars[-1]
        slip = cfg.slippage_bps / 10_000.0
        exit_fill = last.close * (1.0 - slip)
        exit_fee = _fee(abs(exit_fill * position["qty"]), cfg)
        pnl = (exit_fill - position["entry"]) * position["qty"] - exit_fee
        equity += pnl
        trades.append(TrailingTrade(
            entry_ts=position["ts"], exit_ts=last.ts,
            entry_price=position["entry"], exit_price=exit_fill,
            qty=position["qty"], pnl=pnl,
            pnl_pct=100.0 * pnl / cfg.initial_equity,
            bars_held=len(bars) - 1 - position["index"], reason="eod"))
        curve[-1] = equity
    return TrailingResult(cfg.initial_equity, equity, trades, curve)


def summarize_trailing(result: TrailingResult) -> dict:
    pnls = [trade.pnl for trade in result.trades]
    wins = [pnl for pnl in pnls if pnl > 0]
    losses = [pnl for pnl in pnls if pnl < 0]
    curve = result.equity_curve or [result.initial_equity]
    peak = curve[0]
    max_dd = 0.0
    for value in curve:
        peak = max(peak, value)
        if peak > 0:
            max_dd = max(max_dd, 100.0 * (peak - value) / peak)
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    return {
        "trades": len(pnls),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": round(len(wins) / len(pnls), 4) if pnls else 0.0,
        "net_pnl": round(result.final_equity - result.initial_equity, 6),
        "return_pct": round(100.0 * (result.final_equity
                                     - result.initial_equity)
                            / result.initial_equity, 4),
        "profit_factor": (round(gross_profit / gross_loss, 4)
                          if gross_loss > 0 else None),
        "max_drawdown_pct": round(max_dd, 4),
        "best_trade_pct": round(max((trade.pnl_pct for trade in result.trades),
                                    default=0.0), 4),
        "worst_trade_pct": round(min((trade.pnl_pct for trade in result.trades),
                                     default=0.0), 4),
    }
