"""Event-driven OHLCV backtester with the 1% / 1% / time-stop rules."""
from __future__ import annotations

from dataclasses import dataclass

from .costs import CostModel
from .risk import RiskConfig, RiskError, plan_position
from .types import BacktestResult, Bar, Trade


@dataclass(frozen=True)
class BacktestConfig:
    initial_equity: float = 10_000.0
    cost_model: CostModel = CostModel()
    risk: RiskConfig = RiskConfig()
    exit_on_flat_signal: bool = False
    close_at_end: bool = True


@dataclass
class _OpenPosition:
    side: int
    entry_price: float
    entry_ts: int
    entry_index: int
    qty: float
    notional: float
    entry_fee: float
    stop_price: float
    target_price: float
    equity_at_entry: float
    leverage: float


def _exit_on_bar(position: _OpenPosition, bar: Bar,
                 cfg: BacktestConfig, bars_held: int) -> tuple[float, str] | None:
    """Return (raw exit price, reason) using conservative intrabar ordering."""
    side = position.side
    stop_hit = (bar.low <= position.stop_price if side > 0
                else bar.high >= position.stop_price)
    target_hit = (bar.high >= position.target_price if side > 0
                  else bar.low <= position.target_price)
    if stop_hit:
        if side > 0:
            return min(position.stop_price, bar.open), "stop"
        return max(position.stop_price, bar.open), "stop"
    if target_hit:
        if side > 0:
            return max(position.target_price, bar.open), "target"
        return min(position.target_price, bar.open), "target"
    if bars_held >= cfg.risk.max_hold_bars:
        return bar.close, "time"
    return None


def run_backtest(bars: list[Bar], signals: list[int],
                 cfg: BacktestConfig | None = None) -> BacktestResult:
    cfg = cfg or BacktestConfig()
    cfg.risk.validate()
    if len(bars) != len(signals):
        raise ValueError("bars and signals must have the same length")
    if not bars:
        raise ValueError("bars is empty")
    if any(signal not in (-1, 0, 1) for signal in signals):
        raise ValueError("signals must be -1, 0 or 1")
    if any(not bar.valid() for bar in bars):
        raise ValueError("invalid OHLC bar")
    if any(bars[i].ts >= bars[i + 1].ts for i in range(len(bars) - 1)):
        raise ValueError("bars must be strictly increasing by ts")

    equity = cfg.initial_equity
    position: _OpenPosition | None = None
    trades: list[Trade] = []
    curve: list[tuple[int, float]] = []
    skipped = 0

    def close_position(raw_price: float, reason: str, exit_ts: int,
                       exit_index: int) -> None:
        nonlocal equity, position
        assert position is not None
        exit_fill = cfg.cost_model.fill_price(
            position.side, raw_price, entry=False)
        entry_notional = abs(position.entry_price * position.qty)
        exit_notional = abs(exit_fill * position.qty)
        gross = (exit_fill - position.entry_price) * position.qty * position.side
        fees = position.entry_fee + cfg.cost_model.fee(exit_notional)
        funding = cfg.cost_model.funding_cost(
            entry_notional, position.side,
            max(0, exit_ts - position.entry_ts))
        net = gross - fees - funding
        equity += net
        pnl_pct = (100.0 * net / position.equity_at_entry
                   if position.equity_at_entry > 0 else 0.0)
        trades.append(Trade(
            side=position.side,
            entry_ts=position.entry_ts,
            exit_ts=exit_ts,
            entry_price=position.entry_price,
            exit_price=exit_fill,
            qty=position.qty,
            notional=position.notional,
            fees=fees,
            funding=funding,
            pnl=net,
            pnl_pct_equity=pnl_pct,
            bars_held=max(0, exit_index - position.entry_index),
            reason=reason,
            leverage=position.leverage,
        ))
        position = None

    for i, bar in enumerate(bars):
        if equity <= 0:
            curve.append((bar.ts, equity))
            break
        if i == 0:
            curve.append((bar.ts, equity))
            continue

        # Enter at this bar's open using the previous bar's close signal.
        if position is None:
            signal = signals[i - 1]
            if signal:
                entry_fill = cfg.cost_model.fill_price(
                    signal, bar.open, entry=True)
                try:
                    plan = plan_position(signal, entry_fill, equity, cfg.risk)
                except RiskError:
                    skipped += 1
                else:
                    notional = abs(entry_fill * plan.qty)
                    position = _OpenPosition(
                        side=signal,
                        entry_price=entry_fill,
                        entry_ts=bar.ts,
                        entry_index=i,
                        qty=plan.qty,
                        notional=notional,
                        entry_fee=cfg.cost_model.fee(notional),
                        stop_price=plan.stop_price,
                        target_price=plan.target_price,
                        equity_at_entry=equity,
                        leverage=plan.effective_leverage,
                    )

        if position is not None:
            bars_held = i - position.entry_index
            exit_info: tuple[float, str] | None = None
            if signals[i - 1] == -position.side:
                exit_info = (bar.open, "signal")
            elif cfg.exit_on_flat_signal and signals[i - 1] == 0:
                exit_info = (bar.open, "flat")
            else:
                exit_info = _exit_on_bar(position, bar, cfg, bars_held)
            if exit_info is not None:
                close_position(exit_info[0], exit_info[1], bar.ts, i)

        curve.append((bar.ts, equity))

    if position is not None and cfg.close_at_end:
        last = bars[-1]
        close_position(last.close, "eod", last.ts, len(bars) - 1)
        if curve:
            curve[-1] = (last.ts, equity)

    result = BacktestResult(
        initial_equity=cfg.initial_equity,
        final_equity=equity,
        trades=trades,
        equity_curve=curve,
    )
    result.skipped_entries = skipped
    return result
