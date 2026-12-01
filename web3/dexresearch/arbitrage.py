"""Cross-DEX Uniswap-v2 arbitrage scanner (read-only, no execution)."""
from __future__ import annotations

from dataclasses import dataclass

from .costs import GasModel, net_profit_usd
from .v2 import V2Pool, quote_v2


@dataclass(frozen=True)
class ArbOpportunity:
    token_in: str
    token_mid: str
    buy_pool: str
    sell_pool: str
    amount_in: float
    amount_mid: float
    amount_out: float
    gross_profit: float
    gas_usd: float
    net_profit: float
    net_profit_usd: float
    buy_impact_pct: float
    sell_impact_pct: float

    @property
    def profitable(self) -> bool:
        return self.net_profit > 0


def scan_v2_arbitrage(pool_a: V2Pool, pool_b: V2Pool, token_in: str,
                      max_input: float, steps: int = 200,
                      gas: GasModel | None = None,
                      token_in_usd: float = 1.0,
                      label_a: str = "A",
                      label_b: str = "B") -> ArbOpportunity | None:
    """Scan buy-on-A/sell-on-B and the reverse direction.

    ``max_input`` is in token_in units. The result is the best net-profit
    candidate even if negative; check ``profitable``.
    """
    if max_input <= 0 or steps < 1:
        raise ValueError("max_input and steps must be positive")
    gas = gas or GasModel()
    best: ArbOpportunity | None = None
    for buy, sell, buy_label, sell_label in (
            (pool_a, pool_b, label_a, label_b),
            (pool_b, pool_a, label_b, label_a)):
        for i in range(1, steps + 1):
            amount_in = max_input * i / steps
            first = quote_v2(buy, token_in, amount_in)
            second = quote_v2(sell, first.token_out, first.amount_out)
            gross = second.amount_out - amount_in
            net_usd = net_profit_usd(gross, token_in_usd, gas)
            candidate = ArbOpportunity(
                token_in=token_in,
                token_mid=first.token_out,
                buy_pool=buy_label,
                sell_pool=sell_label,
                amount_in=amount_in,
                amount_mid=first.amount_out,
                amount_out=second.amount_out,
                gross_profit=gross,
                gas_usd=gas.gas_usd(),
                net_profit=gross - gas.gas_usd() / token_in_usd,
                net_profit_usd=net_usd,
                buy_impact_pct=first.price_impact_pct,
                sell_impact_pct=second.price_impact_pct,
            )
            if best is None or candidate.net_profit_usd > best.net_profit_usd:
                best = candidate
    return best
