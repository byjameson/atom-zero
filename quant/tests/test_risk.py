"""1% equity risk/target sizing and leverage caps."""
from __future__ import annotations

import pytest

from quantbot.risk import RiskConfig, RiskError, plan_position


def test_default_plan_is_one_percent_price_move() -> None:
    plan = plan_position(1, 100.0, 1000.0, RiskConfig())
    assert plan.notional == 1000.0
    assert plan.effective_leverage == 1.0
    assert plan.price_stop_pct == pytest.approx(1.0)
    assert plan.price_target_pct == pytest.approx(1.0)
    assert plan.stop_price == pytest.approx(99.0)
    assert plan.target_price == pytest.approx(101.0)
    assert plan.liquidation_price < plan.stop_price < 100.0


def test_short_plan_mirrors_long() -> None:
    plan = plan_position(-1, 100.0, 1000.0, RiskConfig())
    assert plan.stop_price == pytest.approx(101.0)
    assert plan.target_price == pytest.approx(99.0)
    assert plan.liquidation_price > plan.stop_price > 100.0


def test_notional_cap_reduces_price_distance() -> None:
    cfg = RiskConfig(margin_fraction=0.5, leverage=10.0,
                     max_notional_multiple=2.0)
    plan = plan_position(1, 100.0, 1000.0, cfg)
    assert plan.notional == 2000.0
    assert plan.effective_leverage == 2.0
    assert plan.price_stop_pct == pytest.approx(0.5)


def test_invalid_side_and_leverage() -> None:
    with pytest.raises(RiskError):
        plan_position(2, 100.0, 1000.0, RiskConfig())
    with pytest.raises(RiskError):
        plan_position(1, 100.0, 1000.0, RiskConfig(leverage=0.5))


def test_stop_beyond_liquidation_is_rejected() -> None:
    with pytest.raises(RiskError):
        plan_position(1, 100.0, 1000.0,
                      RiskConfig(leverage=100.0, max_notional_multiple=1.0))
