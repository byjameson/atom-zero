"""Simple delta-neutral funding-carry research (no basis/spot prices yet).

Model: short perp + long spot, enter when the funding rate is above a threshold,
exit when it falls below a lower threshold. Price PnL is assumed hedged to zero;
the model books funding, perp fees and spot fees only. It deliberately ignores
basis, borrow, transfer and liquidation risk.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CarryConfig:
    equity: float = 10_000.0
    leverage: float = 1.0
    entry_rate: float = 0.00005
    exit_rate: float = 0.00001
    perp_fee_bps: float = 4.0
    spot_fee_bps: float = 4.0


@dataclass
class CarryResult:
    trades: int
    funding: float
    fees: float
    net: float
    return_pct: float
    equity_curve: list[float] = field(default_factory=list)
    periods_in_market: int = 0


def run_funding_carry(events: list[dict], cfg: CarryConfig) -> CarryResult:
    if not events:
        raise ValueError("no funding events")
    if cfg.entry_rate <= cfg.exit_rate:
        raise ValueError("entry_rate must exceed exit_rate")
    if cfg.leverage < 1 or cfg.equity <= 0:
        raise ValueError("invalid equity/leverage")
    equity = cfg.equity
    notional = equity * cfg.leverage
    round_trip_fee = notional * (cfg.perp_fee_bps + cfg.spot_fee_bps) / 10_000.0
    in_position = False
    funding_total = 0.0
    fees_total = 0.0
    trades = 0
    periods = 0
    curve = [equity]
    for event in events:
        rate = float(event["rate"])
        if not in_position and rate >= cfg.entry_rate:
            in_position = True
            trades += 1
            equity -= round_trip_fee
            fees_total += round_trip_fee
        elif in_position and rate <= cfg.exit_rate:
            in_position = False
            equity -= round_trip_fee
            fees_total += round_trip_fee
        if in_position:
            income = notional * rate
            funding_total += income
            equity += income
            periods += 1
        curve.append(equity)
    if in_position:
        equity -= round_trip_fee
        fees_total += round_trip_fee
        curve[-1] = equity
    return CarryResult(
        trades=trades,
        funding=funding_total,
        fees=fees_total,
        net=equity - cfg.equity,
        return_pct=100.0 * (equity - cfg.equity) / cfg.equity,
        equity_curve=curve,
        periods_in_market=periods,
    )
