"""Read-only token safety checks via GoPlus (no wallet, no signing)."""
from __future__ import annotations

import json
import urllib.parse
from dataclasses import dataclass

from .http import get_json

GOPLUS = "https://api.gopluslabs.io/api/v1/token_security/{chain_id}"


@dataclass(frozen=True)
class TokenSecurity:
    address: str
    is_honeypot: bool
    cannot_sell_all: bool
    is_open_source: bool
    is_proxy: bool
    is_mintable: bool
    buy_tax_pct: float
    sell_tax_pct: float
    holder_count: int
    lp_holder_count: int


def _flag(data: dict, key: str) -> bool:
    return str(data.get(key, "0")) == "1"


def _float(data: dict, key: str) -> float:
    try:
        return float(data.get(key, 0) or 0)
    except (TypeError, ValueError):
        return 0.0


def parse_security(address: str, data: dict) -> TokenSecurity:
    return TokenSecurity(
        address=address.lower(),
        is_honeypot=_flag(data, "is_honeypot"),
        cannot_sell_all=_flag(data, "cannot_sell_all"),
        is_open_source=_flag(data, "is_open_source"),
        is_proxy=_flag(data, "is_proxy"),
        is_mintable=_flag(data, "is_mintable"),
        buy_tax_pct=_float(data, "buy_tax") * 100.0,
        sell_tax_pct=_float(data, "sell_tax") * 100.0,
        holder_count=int(_float(data, "holder_count")),
        lp_holder_count=len(data.get("lp_holders") or []),
    )


def risk_reasons(security: TokenSecurity, max_tax_pct: float = 10.0,
                 min_holders: int = 100) -> list[str]:
    reasons = []
    if security.is_honeypot:
        reasons.append("honeypot")
    if security.cannot_sell_all:
        reasons.append("cannot_sell_all")
    if not security.is_open_source:
        reasons.append("not_open_source")
    if security.is_proxy:
        reasons.append("proxy_contract")
    if security.is_mintable:
        reasons.append("mintable")
    if security.buy_tax_pct > max_tax_pct:
        reasons.append("buy_tax_high")
    if security.sell_tax_pct > max_tax_pct:
        reasons.append("sell_tax_high")
    if security.holder_count < min_holders:
        reasons.append("few_holders")
    return reasons


def fetch_token_security(address: str, chain_id: int = 56,
                         timeout: float = 20.0) -> TokenSecurity:
    if len(address) != 42 or not address.startswith("0x"):
        raise ValueError("address must be 0x + 40 hex chars")
    url = (GOPLUS.format(chain_id=chain_id) + "?"
           + urllib.parse.urlencode({"contract_addresses": address.lower()}))
    payload = get_json(url, timeout=timeout)
    result = payload.get("result") or {}
    if not result:
        raise RuntimeError("GoPlus returned no result")
    key = next(iter(result))
    return parse_security(address, result[key])
