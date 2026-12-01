"""Cost model: taker fees, adverse slippage and approximate funding."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CostModel:
    """All rates are in basis points (1 bp = 0.01%).

    Binance USDⓈ-M standard taker is 4 bps; use your own VIP tier if different.
    Slippage should be measured from real fills, not guessed.
    """

    taker_fee_bps: float = 4.0
    slippage_bps: float = 1.0
    funding_bps_per_8h: float = 0.0

    def fill_price(self, side: int, price: float, entry: bool) -> float:
        """Adverse fill: longs pay up on entry and sell down on exit."""
        slip = self.slippage_bps / 10_000.0
        if side > 0:
            return price * (1.0 + slip) if entry else price * (1.0 - slip)
        return price * (1.0 - slip) if entry else price * (1.0 + slip)

    def fee(self, notional: float) -> float:
        return abs(notional) * self.taker_fee_bps / 10_000.0

    def funding_cost(self, notional: float, side: int,
                     holding_ms: int) -> float:
        """Approximate funding paid by longs for a positive rate.

        Positive funding: longs pay, shorts receive. The result is a cost
        (positive = reduces PnL) for the position side.
        """
        if self.funding_bps_per_8h == 0.0 or holding_ms <= 0:
            return 0.0
        periods = holding_ms / (8 * 3600 * 1000)
        return (abs(notional) * self.funding_bps_per_8h / 10_000.0
                * side * periods)
