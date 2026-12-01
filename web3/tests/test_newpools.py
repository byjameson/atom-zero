"""New-pool discovery tests with synthetic GeckoTerminal payloads (no network)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from dexresearch.newpools import (MAX_PAGES, fetch_new_pools_bsc,
                                  parse_new_pool, screen_new_pools)
from dexresearch.trending import TrendingPool


def payload(name: str = "NEW / WBNB", address: str = "0xpool1",
            created_hours_ago: float = 1.0, liquidity: str = "20000",
            volume: str = "150000", change_h6: str = "40") -> dict:
    created = (datetime.now(timezone.utc)
               - timedelta(hours=created_hours_ago)).isoformat().replace(
                   "+00:00", "Z")
    return {
        "attributes": {
            "name": name,
            "address": address,
            "base_token_price_usd": "0.01",
            "reserve_in_usd": liquidity,
            "volume_usd": {"h24": volume},
            "price_change_percentage": {"h1": "2", "h6": change_h6,
                                        "h24": "80"},
            "pool_created_at": created,
            "transactions": {"h24": {"buys": 30, "sells": 20}},
            "fdv_usd": "500000",
        },
        "relationships": {
            "base_token": {"data": {"id": "bsc_0xbase"}},
            "quote_token": {"data": {"id": "bsc_0xquote"}},
            "dex": {"data": {"id": "pancakeswap-v3-bsc"}},
        },
    }


def pool(age_days: float, liquidity: float, volume: float, change_h6: float,
         address: str = "0xpool") -> TrendingPool:
    return TrendingPool(
        "NEW / WBNB", address, "pancakeswap-v3-bsc", "NEW", "0xbase", "WBNB",
        1.0, volume, liquidity, 1.0, change_h6, 5.0, age_days, 30, 20,
        500_000.0)


def test_parse_new_pool() -> None:
    parsed = parse_new_pool(payload())
    assert parsed is not None
    assert parsed.name == "NEW / WBNB"
    assert parsed.base_symbol == "NEW"
    assert parsed.base_address == "0xbase"
    assert parsed.liquidity_usd == 20000
    assert parsed.volume_h24 == 150000
    assert parsed.change_h6 == 40
    assert parsed.age_days < 0.1


def test_parse_new_pool_skips_malformed_rows() -> None:
    missing_attrs = {"relationships": {}}
    null_transactions = payload()
    null_transactions["attributes"]["transactions"] = None
    bad_created = payload()
    bad_created["attributes"]["pool_created_at"] = None

    assert parse_new_pool(missing_attrs) is None
    assert parse_new_pool(null_transactions) is None
    assert parse_new_pool(bad_created) is None
    assert parse_new_pool("not-a-dict") is None  # type: ignore[arg-type]


def test_fetch_paginates_skips_bad_rows_and_dedupes(monkeypatch) -> None:
    calls: list[str] = []
    pages = {
        1: {"data": [payload("AAA / WBNB", "0xaaa"),
                     {"attributes": {}},
                     "not-a-pool",
                     payload("BBB / WBNB", "0xbbb")]},
        2: {"data": [payload("AAA / WBNB", "0xaaa"),
                     payload("CCC / WBNB", "0xccc")]},
    }

    def fake_get_json(url, headers=None, timeout=20.0, **kwargs):
        calls.append(url)
        return pages[int(url.rsplit("page=", 1)[1])]

    monkeypatch.setattr("dexresearch.newpools.get_json", fake_get_json)
    pools = fetch_new_pools_bsc(pages=2)

    assert [item.name for item in pools] == [
        "AAA / WBNB", "BBB / WBNB", "CCC / WBNB"]
    assert calls == [
        "https://api.geckoterminal.com/api/v2/networks/bsc/new_pools?page=1",
        "https://api.geckoterminal.com/api/v2/networks/bsc/new_pools?page=2",
    ]


def test_fetch_stops_on_empty_page(monkeypatch) -> None:
    calls: list[str] = []

    def fake_get_json(url, headers=None, timeout=20.0, **kwargs):
        calls.append(url)
        return {"data": [payload()] if len(calls) == 1 else []}

    monkeypatch.setattr("dexresearch.newpools.get_json", fake_get_json)
    pools = fetch_new_pools_bsc(pages=3)

    assert len(pools) == 1
    assert len(calls) == 2


def test_fetch_stops_when_next_link_is_null(monkeypatch) -> None:
    calls: list[str] = []

    def fake_get_json(url, headers=None, timeout=20.0, **kwargs):
        calls.append(url)
        return {"data": [payload()], "links": {"next": None}}

    monkeypatch.setattr("dexresearch.newpools.get_json", fake_get_json)
    pools = fetch_new_pools_bsc(pages=2)

    assert len(pools) == 1
    assert len(calls) == 1


def test_fetch_rejects_unexpected_payload(monkeypatch) -> None:
    monkeypatch.setattr("dexresearch.newpools.get_json",
                        lambda *args, **kwargs: [])
    with pytest.raises(RuntimeError):
        fetch_new_pools_bsc()


def test_fetch_validates_pages() -> None:
    with pytest.raises(ValueError):
        fetch_new_pools_bsc(pages=0)
    with pytest.raises(ValueError):
        fetch_new_pools_bsc(pages=MAX_PAGES + 1)


def test_screen_new_pools_defaults() -> None:
    fresh_high = pool(0.25, 10_000, 200_000, 60, "0x1")
    fresh_low = pool(0.5, 8_000, 80_000, 5, "0x2")
    stale = pool(3.0, 10_000, 200_000, 100, "0x3")
    thin = pool(0.1, 500, 200_000, 100, "0x4")
    quiet = pool(0.1, 10_000, 1_000, 100, "0x5")

    selected = screen_new_pools(
        [fresh_low, stale, thin, quiet, fresh_high])

    assert selected == [fresh_high, fresh_low]


def test_screen_new_pools_allows_newborn_price_change() -> None:
    # First-trade moves are routinely in the millions of percent; the default
    # must not discard them, but an explicit cap still works.
    newborn = pool(0.01, 28_000, 14_000, 25_000_000, "0x1")
    assert screen_new_pools([newborn]) == [newborn]
    assert screen_new_pools([newborn], max_abs_change_h6=1_000) == []


def test_screen_new_pools_validates_age_range() -> None:
    with pytest.raises(ValueError):
        screen_new_pools([], min_age_days=2.0, max_age_days=1.0)
