"""Position sizing and the 1% profit / 1% loss / time-stop rules.

The percentages are **of equity**, not of margin or price. Price distances are
derived from the position notional, so leverage changes the price stop, not the
maximum account loss.
"""
from __future__ import annotations

from dataclasses import dataclass


class RiskError(ValueError):
    pass


@dataclass(frozen=True)
class RiskConfig:
    equity_risk_pct: float = 1.0
    equity_target_pct: float = 1.0
    margin_fraction: float = 0.2
    leverage: float = 5.0
    max_hold_bars: int = 30
    max_notional_multiple: float = 2.0
    maintenance_margin_rate: float = 0.005
    allow_long: bool = True
    allow_short: bool = True

    def validate(self) -> None:
        if not (0 < self.equity_risk_pct <= 100):
            raise RiskError("equity_risk_pct must be in (0, 100]")
        if not (0 < self.equity_target_pct <= 100):
            raise RiskError("equity_target_pct must be in (0, 100]")
        if not (0 < self.margin_fraction <= 1):
            raise RiskError("margin_fraction must be in (0, 1]")
        if self.leverage < 1:
            raise RiskError("leverage must be >= 1")
        if self.max_hold_bars < 1:
            raise RiskError("max_hold_bars must be >= 1")
        if self.max_notional_multiple <= 0:
            raise RiskError("max_notional_multiple must be > 0")
        if not (0 <= self.maintenance_margin_rate < 0.5):
            raise RiskError("maintenance_margin_rate must be in [0, 0.5)")


@dataclass(frozen=True)
class PositionPlan:
    side: int
    entry_price: float
    qty: float
    notional: float
    margin: float
    stop_price: float
    target_price: float
    liquidation_price: float
    price_stop_pct: float
    price_target_pct: float
    effective_leverage: float


def plan_position(side: int, entry_price: float, equity: float,
                  cfg: RiskConfig) -> PositionPlan:
    """Size a position so a stop costs ``equity_risk_pct`` of equity.

    ``max_notional_multiple`` caps total exposure relative to equity. With the
    defaults (20% margin, 5x, 2x cap) notional is 1x equity, so a 1% price move
    is 1% of equity.
    """
    cfg.validate()
    if side not in (-1, 1):
        raise RiskError("side must be -1 or 1")
    if entry_price <= 0 or equity <= 0:
        raise RiskError("entry_price and equity must be positive")
    if side > 0 and not cfg.allow_long:
        raise RiskError("longs disabled")
    if side < 0 and not cfg.allow_short:
        raise RiskError("shorts disabled")

    requested = equity * cfg.margin_fraction * cfg.leverage
    notional = min(requested, equity * cfg.max_notional_multiple)
    margin = notional / cfg.leverage
    qty = notional / entry_price
    risk_amount = equity * cfg.equity_risk_pct / 100.0
    target_amount = equity * cfg.equity_target_pct / 100.0
    stop_distance = risk_amount / qty
    target_distance = target_amount / qty
    stop = entry_price - side * stop_distance
    target = entry_price + side * target_distance
    if stop <= 0:
        raise RiskError("stop price is not positive; reduce risk or leverage")
    if side > 0:
        liquidation = entry_price * (
            1.0 - 1.0 / cfg.leverage + cfg.maintenance_margin_rate)
        if stop <= liquidation:
            raise RiskError("stop is beyond liquidation; reduce leverage")
    else:
        liquidation = entry_price * (
            1.0 + 1.0 / cfg.leverage - cfg.maintenance_margin_rate)
        if stop >= liquidation:
            raise RiskError("stop is beyond liquidation; reduce leverage")
    return PositionPlan(
        side=side,
        entry_price=entry_price,
        qty=qty,
        notional=notional,
        margin=margin,
        stop_price=stop,
        target_price=target,
        liquidation_price=liquidation,
        price_stop_pct=100.0 * stop_distance / entry_price,
        price_target_pct=100.0 * target_distance / entry_price,
        effective_leverage=notional / equity,
    )
