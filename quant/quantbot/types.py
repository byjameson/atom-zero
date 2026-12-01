"""Core market and trade types."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Bar:
    """One OHLCV bar. ``ts`` is the open time in UTC milliseconds."""

    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    def valid(self) -> bool:
        return (
            self.ts > 0
            and self.open > 0
            and self.high > 0
            and self.low > 0
            and self.close > 0
            and self.high >= max(self.open, self.close)
            and self.low <= min(self.open, self.close)
        )


@dataclass
class Trade:
    side: int
    entry_ts: int
    exit_ts: int
    entry_price: float
    exit_price: float
    qty: float
    notional: float
    fees: float
    funding: float
    pnl: float
    pnl_pct_equity: float
    bars_held: int
    reason: str
    leverage: float = 1.0

    @property
    def is_win(self) -> bool:
        return self.pnl > 0


@dataclass
class BacktestResult:
    initial_equity: float
    final_equity: float
    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[tuple[int, float]] = field(default_factory=list)
    skipped_entries: int = 0

    @property
    def net_pnl(self) -> float:
        return self.final_equity - self.initial_equity

    @property
    def return_pct(self) -> float:
        if self.initial_equity <= 0:
            return 0.0
        return 100.0 * self.net_pnl / self.initial_equity
