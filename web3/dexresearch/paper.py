"""Paper execution gate for DEX opportunities. No wallet, no signing."""
from __future__ import annotations

from dataclasses import dataclass, field

from .arbitrage import ArbOpportunity
from .risk import RiskLimits, check_trade
from .security import TokenSecurity, risk_reasons


@dataclass
class PaperTrade:
    token_in: str
    token_out: str
    amount_in: float
    net_profit_usd: float
    buy_pool: str
    sell_pool: str


@dataclass
class PaperAccount:
    equity_usd: float = 10_000.0
    trades: list[PaperTrade] = field(default_factory=list)


def execute_paper_arbitrage(account: PaperAccount,
                            opportunity: ArbOpportunity,
                            token_in_usd: float,
                            limits: RiskLimits,
                            security_in: TokenSecurity,
                            security_out: TokenSecurity,
                            slippage_bps: float | None = None) -> dict:
    amount_usd = opportunity.amount_in * token_in_usd
    slip = (max(opportunity.buy_impact_pct, opportunity.sell_impact_pct) * 100.0
            if slippage_bps is None else slippage_bps)
    reasons = check_trade(limits, opportunity.token_in, opportunity.token_mid,
                          amount_usd, slip, liquidity_usd=float("inf"))
    reasons += risk_reasons(security_in)
    reasons += risk_reasons(security_out)
    if not opportunity.profitable:
        reasons.append("not_profitable")
    if reasons:
        return {"executed": False, "reasons": reasons}
    account.equity_usd += opportunity.net_profit_usd
    trade = PaperTrade(
        token_in=opportunity.token_in,
        token_out=opportunity.token_mid,
        amount_in=opportunity.amount_in,
        net_profit_usd=opportunity.net_profit_usd,
        buy_pool=opportunity.buy_pool,
        sell_pool=opportunity.sell_pool,
    )
    account.trades.append(trade)
    return {"executed": True, "trade": trade, "equity_usd": account.equity_usd}
