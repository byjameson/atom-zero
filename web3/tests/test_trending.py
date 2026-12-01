"""Trending screener tests with a synthetic GeckoTerminal payload."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from dexresearch.trending import parse_pool, screen_pools


def payload(change_h6: str = "25.0", liquidity: str = "500000",
            volume: str = "3000000") -> dict:
    created = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat().replace("+00:00", "Z")
    return {
        "attributes": {
            "name": "TEST / USDT 0.25%",
            "address": "0xpool",
            "base_token_price_usd": "0.42",
            "reserve_in_usd": liquidity,
            "volume_usd": {"h24": volume},
            "price_change_percentage": {"h1": "5", "h6": change_h6, "h24": "40"},
            "pool_created_at": created,
            "transactions": {"h24": {"buys": 100, "sells": 120}},
            "fdv_usd": "10000000",
        },
        "relationships": {
            "base_token": {"data": {"id": "bsc_0xbase"}},
            "quote_token": {"data": {"id": "bsc_0xquote"}},
            "dex": {"data": {"id": "pancakeswap-v3-bsc"}},
        },
    }


def test_parse_pool() -> None:
    pool = parse_pool(payload())
    assert pool.base_symbol == "TEST"
    assert pool.base_address == "0xbase"
    assert pool.liquidity_usd == 500000
    assert pool.change_h6 == 25
    assert pool.age_days >= 29


def test_screen_filters_and_ranks() -> None:
    a = parse_pool(payload("80"))
    b = parse_pool(payload("10", liquidity="1000"))
    selected = screen_pools([a, b], min_liquidity_usd=250000,
                            min_volume_h24=1_000_000, min_age_days=7)
    assert selected == [a]


def test_screen_rejects_insane_change() -> None:
    pool = parse_pool(payload("500"))
    assert screen_pools([pool], max_abs_change_h6=200) == []
