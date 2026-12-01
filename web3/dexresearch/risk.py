"""Allowlist and per-trade limits for on-chain research.

This module never signs or sends a transaction. It only returns reason codes
that a future execution layer must enforce.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskLimits:
    allowed_tokens: frozenset[str]
    max_trade_usd: float = 50.0
    max_slippage_bps: float = 100.0
    min_liquidity_usd: float = 50_000.0

    def __post_init__(self) -> None:
        if self.max_trade_usd <= 0:
            raise ValueError("max_trade_usd must be positive")
        if self.max_slippage_bps < 0:
            raise ValueError("max_slippage_bps must be >= 0")
        if self.min_liquidity_usd < 0:
            raise ValueError("min_liquidity_usd must be >= 0")


def check_trade(limits: RiskLimits, token_in: str, token_out: str,
                amount_usd: float, slippage_bps: float,
                liquidity_usd: float) -> list[str]:
    reasons = []
    if token_in not in limits.allowed_tokens:
        reasons.append(f"token_in_not_allowed:{token_in}")
    if token_out not in limits.allowed_tokens:
        reasons.append(f"token_out_not_allowed:{token_out}")
    if amount_usd > limits.max_trade_usd:
        reasons.append("trade_too_large")
    if slippage_bps > limits.max_slippage_bps:
        reasons.append("slippage_too_high")
    if liquidity_usd < limits.min_liquidity_usd:
        reasons.append("liquidity_too_low")
    return reasons
