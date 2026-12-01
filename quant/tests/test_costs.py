"""Cost model fills, fees and funding direction."""
from __future__ import annotations

from quantbot.costs import CostModel


def test_long_fills_are_adverse() -> None:
    cost = CostModel(slippage_bps=10.0)
    assert cost.fill_price(1, 100.0, entry=True) == 100.1
    assert cost.fill_price(1, 100.0, entry=False) == 99.9


def test_short_fills_are_adverse() -> None:
    cost = CostModel(slippage_bps=10.0)
    assert cost.fill_price(-1, 100.0, entry=True) == 99.9
    assert cost.fill_price(-1, 100.0, entry=False) == 100.1


def test_fee_and_funding_direction() -> None:
    cost = CostModel(taker_fee_bps=4.0, funding_bps_per_8h=1.0)
    assert cost.fee(1000.0) == 0.4
    eight_hours = 8 * 3600 * 1000
    assert cost.funding_cost(1000.0, 1, eight_hours) == 0.1
    assert cost.funding_cost(1000.0, -1, eight_hours) == -0.1
    assert cost.funding_cost(1000.0, 1, 0) == 0.0
