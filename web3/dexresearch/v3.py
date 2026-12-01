"""Single-range Uniswap-v3 exact-input quote.

This is deliberately a **one-tick-range approximation**: it does not cross
initialized ticks. It is useful for a first price-impact model, not for
execution sizing across a full pool.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .v2 import Quote


@dataclass(frozen=True)
class V3Pool:
    token0: str
    token1: str
    liquidity: float
    sqrt_price: float
    fee_bps: float = 500.0

    def validate(self) -> None:
        if self.liquidity <= 0 or self.sqrt_price <= 0:
            raise ValueError("liquidity and sqrt_price must be positive")
        if not (0 <= self.fee_bps < 10_000):
            raise ValueError("fee_bps must be in [0, 10000)")


def quote_v3(pool: V3Pool, token_in: str, amount_in: float) -> Quote:
    pool.validate()
    if amount_in <= 0:
        raise ValueError("amount_in must be positive")
    fee = pool.fee_bps / 10_000.0
    after_fee = amount_in * (1.0 - fee)
    sqrt_p = pool.sqrt_price
    if token_in == pool.token0:
        token_out = pool.token1
        sqrt_next = (pool.liquidity * sqrt_p
                     / (pool.liquidity + after_fee * sqrt_p))
        amount_out = pool.liquidity * (sqrt_p - sqrt_next)
        spot = sqrt_p * sqrt_p
        execution = amount_out / amount_in
        impact = max(0.0, (spot - execution) / spot * 100.0) if spot else 0.0
    elif token_in == pool.token1:
        token_out = pool.token0
        sqrt_next = sqrt_p + after_fee / pool.liquidity
        amount_out = pool.liquidity * (1.0 / sqrt_p - 1.0 / sqrt_next)
        spot = 1.0 / (sqrt_p * sqrt_p)
        execution = amount_out / amount_in
        impact = max(0.0, (spot - execution) / spot * 100.0) if spot else 0.0
    else:
        raise ValueError(f"token {token_in} not in pool")
    if not math.isfinite(amount_out) or amount_out <= 0:
        raise ValueError("amount_out is not finite/positive")
    return Quote(
        token_in=token_in,
        token_out=token_out,
        amount_in=amount_in,
        amount_out=amount_out,
        fee_amount=amount_in * fee,
        spot_price=spot,
        execution_price=execution,
        price_impact_pct=impact,
    )
