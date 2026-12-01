"""Read-only BSC trending-pool screener (GeckoTerminal)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from .http import get_json

TRENDING_BSC = "https://api.geckoterminal.com/api/v2/networks/bsc/trending_pools"


@dataclass(frozen=True)
class TrendingPool:
    name: str
    address: str
    dex: str
    base_symbol: str
    base_address: str
    quote_symbol: str
    price_usd: float
    volume_h24: float
    liquidity_usd: float
    change_h1: float
    change_h6: float
    change_h24: float
    age_days: float
    buys_h24: int
    sells_h24: int
    fdv_usd: float
    quote_address: str = ""


def _f(value) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _token_id(raw: str) -> tuple[str, str]:
    # GeckoTerminal ids look like "bsc_0xabc..." or "solana_<mint>".
    network, _, address = str(raw).partition("_")
    return network, address


def parse_pool(item: dict, now: datetime | None = None) -> TrendingPool:
    attrs = item["attributes"]
    rel = item.get("relationships", {})
    base_raw = (rel.get("base_token", {}).get("data", {}) or {}).get("id", "")
    quote_raw = (rel.get("quote_token", {}).get("data", {}) or {}).get("id", "")
    _bn, base_address = _token_id(base_raw)
    _qn, _quote_address = _token_id(quote_raw)
    dex = (rel.get("dex", {}).get("data", {}) or {}).get("id", "")
    created = datetime.fromisoformat(
        str(attrs.get("pool_created_at", "")).replace("Z", "+00:00"))
    now = now or datetime.now(timezone.utc)
    age_days = max(0.0, (now - created).total_seconds() / 86400.0)
    changes = attrs.get("price_change_percentage", {}) or {}
    volume = attrs.get("volume_usd", {}) or {}
    tx = attrs.get("transactions", {}).get("h24", {}) or {}
    name = str(attrs.get("name", ""))
    base_symbol = name.split("/")[0].strip() if "/" in name else name
    quote_symbol = name.split("/")[1].split()[0] if "/" in name else ""
    return TrendingPool(
        name=name,
        address=str(attrs.get("address", "")),
        dex=dex,
        base_symbol=base_symbol,
        base_address=base_address,
        quote_symbol=quote_symbol,
        price_usd=_f(attrs.get("base_token_price_usd")),
        volume_h24=_f(volume.get("h24")),
        liquidity_usd=_f(attrs.get("reserve_in_usd")),
        change_h1=_f(changes.get("h1")),
        change_h6=_f(changes.get("h6")),
        change_h24=_f(changes.get("h24")),
        age_days=round(age_days, 2),
        buys_h24=int(tx.get("buys", 0) or 0),
        sells_h24=int(tx.get("sells", 0) or 0),
        fdv_usd=_f(attrs.get("fdv_usd")),
        quote_address=_quote_address,
    )


def fetch_trending_bsc(timeout: float = 20.0,
                       duration: str = "24h") -> list[TrendingPool]:
    if duration not in {"1h", "6h", "24h"}:
        raise ValueError("duration must be 1h, 6h or 24h")
    data = get_json(TRENDING_BSC + f"?duration={duration}",
                    headers={"Accept": "application/json"}, timeout=timeout)
    return [parse_pool(item) for item in data.get("data", [])]


def screen_pools(pools: list[TrendingPool], min_liquidity_usd: float = 250_000,
                 min_volume_h24: float = 1_000_000,
                 min_age_days: float = 7.0,
                 max_abs_change_h6: float = 200.0) -> list[TrendingPool]:
    selected = [
        pool for pool in pools
        if pool.liquidity_usd >= min_liquidity_usd
        and pool.volume_h24 >= min_volume_h24
        and pool.age_days >= min_age_days
        and abs(pool.change_h6) <= max_abs_change_h6
    ]
    return sorted(selected, key=lambda pool: abs(pool.change_h6), reverse=True)
