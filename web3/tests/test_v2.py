"""Uniswap-v2 quote, fee and price-impact math."""
from __future__ import annotations

import math

import pytest

from dexresearch.v2 import V2Pool, quote_v2


def test_v2_quote_matches_constant_product() -> None:
    pool = V2Pool("WETH", "USDC", 1_000_000.0, 2_000_000.0, fee_bps=30)
    quote = quote_v2(pool, "WETH", 1000.0)
    expected = 2_000_000.0 * (1000.0 * 0.997) / (1_000_000.0 + 1000.0 * 0.997)
    assert quote.amount_out == pytest.approx(expected)
    assert quote.fee_amount == pytest.approx(3.0)
    assert quote.spot_price == pytest.approx(2.0)
    assert quote.execution_price < quote.spot_price
    assert 0 < quote.price_impact_pct < 1


def test_v2_reverse_direction() -> None:
    pool = V2Pool("WETH", "USDC", 1_000_000.0, 2_000_000.0)
    quote = quote_v2(pool, "USDC", 2000.0)
    assert quote.token_out == "WETH"
    assert quote.amount_out > 990.0


def test_v2_rejects_unknown_token() -> None:
    pool = V2Pool("WETH", "USDC", 1_000_000.0, 2_000_000.0)
    with pytest.raises(ValueError):
        quote_v2(pool, "DAI", 1.0)
    with pytest.raises(ValueError):
        quote_v2(V2Pool("A", "B", 0, 1), "A", 1.0)


def test_v2_decimals_are_recorded_and_validated() -> None:
    pool = V2Pool("USDC", "WETH", 1_000_000.0, 500.0,
                  decimals0=6, decimals1=18)
    pool.validate()
    assert pool.decimals0 == 6
    assert pool.decimals1 == 18
    with pytest.raises(ValueError):
        V2Pool("A", "B", 1, 1, decimals0=-1).validate()
