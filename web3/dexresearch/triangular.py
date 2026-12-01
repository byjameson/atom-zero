"""Triangular arbitrage scanner over a set of Uniswap-v2 pools."""
from __future__ import annotations

from dataclasses import dataclass

from .costs import GasModel
from .v2 import Quote, V2Pool, quote_v2


@dataclass(frozen=True)
class CycleResult:
    path: tuple[str, ...]
    amount_in: float
    amount_out: float
    gross_profit: float
    gas_usd: float
    net_profit: float
    net_profit_usd: float
    legs: tuple[Quote, ...]

    @property
    def profitable(self) -> bool:
        return self.net_profit > 0


class PoolBook:
    def __init__(self, pools: list[V2Pool]) -> None:
        self.pools: dict[frozenset[str], V2Pool] = {}
        for pool in pools:
            pool.validate()
            key = frozenset((pool.token0, pool.token1))
            if key in self.pools:
                raise ValueError(f"duplicate pool for {sorted(key)}")
            self.pools[key] = pool

    def quote(self, token_in: str, token_out: str, amount: float) -> Quote:
        key = frozenset((token_in, token_out))
        if key not in self.pools:
            raise KeyError(f"no pool for {token_in}/{token_out}")
        return quote_v2(self.pools[key], token_in, amount)


def scan_cycle(book: PoolBook, path: list[str], max_input: float,
               steps: int = 100, gas: GasModel | None = None,
               token_in_usd: float = 1.0) -> CycleResult | None:
    if len(path) < 4 or path[0] != path[-1]:
        raise ValueError("path must be a cycle of at least 3 tokens")
    if max_input <= 0 or steps < 1:
        raise ValueError("max_input and steps must be positive")
    gas = gas or GasModel()
    best: CycleResult | None = None
    for i in range(1, steps + 1):
        amount = max_input * i / steps
        legs: list[Quote] = []
        current = amount
        for left, right in zip(path, path[1:]):
            quote = book.quote(left, right, current)
            legs.append(quote)
            current = quote.amount_out
        gross = current - amount
        net_usd = gross * token_in_usd - gas.gas_usd()
        candidate = CycleResult(
            path=tuple(path),
            amount_in=amount,
            amount_out=current,
            gross_profit=gross,
            gas_usd=gas.gas_usd(),
            net_profit=gross - gas.gas_usd() / token_in_usd,
            net_profit_usd=net_usd,
            legs=tuple(legs),
        )
        if best is None or candidate.net_profit_usd > best.net_profit_usd:
            best = candidate
    return best
