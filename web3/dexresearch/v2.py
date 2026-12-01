"""Uniswap-v2 constant-product quotes and price impact."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class V2Pool:
    token0: str
    token1: str
    reserve0: float
    reserve1: float
    fee_bps: float = 30.0
    decimals0: int = 18
    decimals1: int = 18

    def validate(self) -> None:
        if self.reserve0 <= 0 or self.reserve1 <= 0:
            raise ValueError("reserves must be positive")
        if not (0 <= self.fee_bps < 10_000):
            raise ValueError("fee_bps must be in [0, 10000)")
        if not (0 <= self.decimals0 <= 36 and 0 <= self.decimals1 <= 36):
            raise ValueError("decimals must be in [0, 36]")


@dataclass(frozen=True)
class Quote:
    token_in: str
    token_out: str
    amount_in: float
    amount_out: float
    fee_amount: float
    spot_price: float
    execution_price: float
    price_impact_pct: float


def quote_v2(pool: V2Pool, token_in: str, amount_in: float) -> Quote:
    pool.validate()
    if amount_in <= 0:
        raise ValueError("amount_in must be positive")
    if token_in == pool.token0:
        reserve_in, reserve_out = pool.reserve0, pool.reserve1
        token_out = pool.token1
    elif token_in == pool.token1:
        reserve_in, reserve_out = pool.reserve1, pool.reserve0
        token_out = pool.token0
    else:
        raise ValueError(f"token {token_in} not in pool")
    fee = pool.fee_bps / 10_000.0
    amount_in_with_fee = amount_in * (1.0 - fee)
    amount_out = (reserve_out * amount_in_with_fee
                  / (reserve_in + amount_in_with_fee))
    spot = reserve_out / reserve_in
    execution = amount_out / amount_in
    impact = max(0.0, (spot - execution) / spot * 100.0)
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
