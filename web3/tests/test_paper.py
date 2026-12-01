"""Paper execution gate tests."""
from __future__ import annotations

from dexresearch.arbitrage import ArbOpportunity
from dexresearch.paper import PaperAccount, execute_paper_arbitrage
from dexresearch.risk import RiskLimits
from dexresearch.security import TokenSecurity


def safe(address: str) -> TokenSecurity:
    return TokenSecurity(address, False, False, True, False, False,
                         0.0, 0.0, 1000, 2)


def opportunity(profit: float = 5.0) -> ArbOpportunity:
    return ArbOpportunity(
        token_in="WBNB", token_mid="USDT", buy_pool="pancake",
        sell_pool="biswap", amount_in=0.1, amount_mid=56.0,
        amount_out=0.1001, gross_profit=0.0001, gas_usd=0.09,
        net_profit=0.0001 if profit > 0 else -0.0001, net_profit_usd=profit,
        buy_impact_pct=0.25, sell_impact_pct=0.25)


def test_paper_executes_profitable_safe_trade() -> None:
    account = PaperAccount(equity_usd=1000)
    limits = RiskLimits(frozenset({"WBNB", "USDT"}), max_trade_usd=100,
                        max_slippage_bps=100, min_liquidity_usd=0)
    result = execute_paper_arbitrage(account, opportunity(5.0), 560.0, limits,
                                     safe("0x" + "a" * 40),
                                     safe("0x" + "b" * 40))
    assert result["executed"] is True
    assert account.equity_usd == 1005
    assert len(account.trades) == 1


def test_paper_rejects_negative_or_risky() -> None:
    account = PaperAccount(equity_usd=1000)
    limits = RiskLimits(frozenset({"WBNB", "USDT"}), max_trade_usd=100,
                        max_slippage_bps=100, min_liquidity_usd=0)
    bad = safe("0x" + "a" * 40)
    bad = TokenSecurity(bad.address, True, False, True, False, False,
                        0.0, 0.0, 1000, 2)
    result = execute_paper_arbitrage(account, opportunity(-1.0), 560.0, limits,
                                     bad, safe("0x" + "b" * 40))
    assert result["executed"] is False
    assert "honeypot" in result["reasons"]
    assert "not_profitable" in result["reasons"]
    assert account.equity_usd == 1000
