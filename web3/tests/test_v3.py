"""Single-range v3 quote sanity checks."""
from __future__ import annotations

import pytest

from dexresearch.v3 import V3Pool, quote_v3


def test_v3_token1_in() -> None:
    pool = V3Pool("WETH", "USDC", liquidity=1_000_000.0, sqrt_price=1.0,
                  fee_bps=0)
    quote = quote_v3(pool, "USDC", 1000.0)
    expected = 1_000_000.0 * (1.0 - 1.0 / 1.001)
    assert quote.amount_out == pytest.approx(expected)
    assert quote.token_out == "WETH"
    assert quote.price_impact_pct > 0


def test_v3_token0_in() -> None:
    pool = V3Pool("WETH", "USDC", liquidity=1_000_000.0, sqrt_price=1.0,
                  fee_bps=0)
    quote = quote_v3(pool, "WETH", 1000.0)
    expected = 1_000_000.0 * (1.0 - 1_000_000.0 / 1_001_000.0)
    assert quote.amount_out == pytest.approx(expected)
    assert quote.token_out == "USDC"


def test_v3_rejects_bad_pool() -> None:
    with pytest.raises(ValueError):
        quote_v3(V3Pool("A", "B", 0, 1.0), "A", 1.0)
