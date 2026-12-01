"""Arbitrage scanner and gas accounting."""
from __future__ import annotations

import pytest

from dexresearch.arbitrage import scan_v2_arbitrage
from dexresearch.costs import GasModel, net_profit_usd
from dexresearch.risk import RiskLimits, check_trade
from dexresearch.v2 import V2Pool


def test_scan_finds_mispriced_pool() -> None:
    a = V2Pool("WETH", "USDC", 1_000_000.0, 2_000_000.0, fee_bps=0)
    b = V2Pool("WETH", "USDC", 1_000_000.0, 2_100_000.0, fee_bps=0)
    best = scan_v2_arbitrage(a, b, "WETH", max_input=1000.0, steps=100,
                             gas=GasModel(gas_units=0))
    assert best is not None
    assert best.profitable
    assert best.net_profit > 0
    assert best.buy_pool in ("A", "B")


def test_gas_can_kill_the_trade() -> None:
    a = V2Pool("WETH", "USDC", 1_000_000.0, 2_000_000.0, fee_bps=0)
    b = V2Pool("WETH", "USDC", 1_000_000.0, 2_100_000.0, fee_bps=0)
    best = scan_v2_arbitrage(
        a, b, "WETH", max_input=1000.0, steps=100,
        gas=GasModel(gas_units=1_000_000_000, base_fee_gwei=1000,
                     native_usd=3000))
    assert best is not None
    assert not best.profitable


def test_gas_math() -> None:
    gas = GasModel(gas_units=180_000, base_fee_gwei=0.05,
                   priority_fee_gwei=0.01, native_usd=3000)
    assert gas.gas_usd() == pytest.approx(0.0324)
    assert net_profit_usd(1.0, 10.0, gas) == pytest.approx(9.9676)


def test_risk_limits() -> None:
    limits = RiskLimits(frozenset({"WETH", "USDC"}), max_trade_usd=50,
                        max_slippage_bps=100, min_liquidity_usd=10_000)
    assert check_trade(limits, "WETH", "USDC", 20, 50, 20_000) == []
    reasons = check_trade(limits, "WETH", "SCAM", 100, 500, 1_000)
    assert "token_out_not_allowed:SCAM" in reasons
    assert "trade_too_large" in reasons
    assert "slippage_too_high" in reasons
    assert "liquidity_too_low" in reasons
