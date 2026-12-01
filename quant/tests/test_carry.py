"""Funding-carry model tests."""
from __future__ import annotations

import pytest

from quantbot.carry import CarryConfig, run_funding_carry


def test_carry_enters_high_funding_and_pays_fees() -> None:
    events = [{"rate": 0.0002}, {"rate": 0.0002}, {"rate": 0.0002}]
    cfg = CarryConfig(equity=1000, leverage=1, entry_rate=0.0001,
                      exit_rate=0.00001, perp_fee_bps=4, spot_fee_bps=4)
    result = run_funding_carry(events, cfg)
    assert result.trades == 1
    assert result.periods_in_market == 3
    assert result.funding == pytest.approx(0.6)
    assert result.fees == pytest.approx(1.6)
    assert result.net < 0


def test_carry_exits_on_low_funding() -> None:
    events = [{"rate": 0.0002}, {"rate": 0.0002}, {"rate": 0.0},
              {"rate": 0.0002}]
    result = run_funding_carry(events, CarryConfig(
        equity=1000, entry_rate=0.0001, exit_rate=0.00005,
        perp_fee_bps=0, spot_fee_bps=0))
    assert result.trades == 2
    assert result.periods_in_market == 3
    assert result.funding == pytest.approx(0.6)


def test_carry_validation() -> None:
    with pytest.raises(ValueError):
        run_funding_carry([], CarryConfig())
    with pytest.raises(ValueError):
        run_funding_carry([{"rate": 0.0001}], CarryConfig(
            entry_rate=0.00001, exit_rate=0.0001))
