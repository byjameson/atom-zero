"""Read-only GeckoTerminal OHLCV fetch for a BSC pool."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

OHLCV = "https://api.geckoterminal.com/api/v2/networks/{network}/pools/{pool}/ohlcv/{timeframe}"


@dataclass(frozen=True)
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


def parse_ohlcv(rows: list[list]) -> list[Candle]:
    candles = [
        Candle(ts=int(row[0]), open=float(row[1]), high=float(row[2]),
               low=float(row[3]), close=float(row[4]), volume=float(row[5]))
        for row in rows
    ]
    return sorted(candles, key=lambda candle: candle.ts)


def fetch_ohlcv(pool: str, timeframe: str = "hour", limit: int = 1000,
                network: str = "bsc", timeout: float = 20.0) -> list[Candle]:
    if limit < 2 or limit > 1000:
        raise ValueError("limit must be in [2, 1000]")
    url = OHLCV.format(network=network, pool=pool, timeframe=timeframe)
    url += f"?limit={limit}"
    request = urllib.request.Request(
        url, headers={"User-Agent": "atomzero-dexresearch/0.1",
                      "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(f"GeckoTerminal HTTP {exc.code}: {body}") from exc
    rows = (data.get("data", {}).get("attributes", {})
            .get("ohlcv_list", []))
    if not rows:
        raise RuntimeError("GeckoTerminal returned no OHLCV")
    return parse_ohlcv(rows)
