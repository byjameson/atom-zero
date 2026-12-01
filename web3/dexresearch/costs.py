"""Gas and net-profit accounting for on-chain research."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GasModel:
    gas_units: float = 180_000.0
    base_fee_gwei: float = 0.05
    priority_fee_gwei: float = 0.01
    native_usd: float = 3_000.0

    def gas_usd(self) -> float:
        total_gwei = self.base_fee_gwei + self.priority_fee_gwei
        return self.gas_units * total_gwei * 1e-9 * self.native_usd


def net_profit_usd(gross_profit_token: float, token_usd: float,
                   gas: GasModel) -> float:
    return gross_profit_token * token_usd - gas.gas_usd()
