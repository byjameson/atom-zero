"""Token security parsing and risk reasons."""
from __future__ import annotations

from dexresearch.security import parse_security, risk_reasons


def safe_payload() -> dict:
    return {
        "is_honeypot": "0",
        "cannot_sell_all": "0",
        "is_open_source": "1",
        "is_proxy": "0",
        "is_mintable": "0",
        "buy_tax": "0.01",
        "sell_tax": "0.02",
        "holder_count": "1000",
        "lp_holders": [{}, {}],
    }


def test_safe_token_has_no_reasons() -> None:
    token = parse_security("0x" + "a" * 40, safe_payload())
    assert token.buy_tax_pct == 1.0
    assert token.sell_tax_pct == 2.0
    assert risk_reasons(token) == []


def test_risky_token_flags() -> None:
    payload = safe_payload()
    payload.update({"is_honeypot": "1", "cannot_sell_all": "1",
                    "is_open_source": "0", "buy_tax": "0.5",
                    "sell_tax": "0.5", "holder_count": "10"})
    token = parse_security("0x" + "b" * 40, payload)
    reasons = risk_reasons(token)
    for reason in ("honeypot", "cannot_sell_all", "not_open_source",
                   "buy_tax_high", "sell_tax_high", "few_holders"):
        assert reason in reasons
