"""Binance USDⓈ-M public data download (no API key, no orders)."""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .types import Bar

FAPI = "https://fapi.binance.com"
TESTNET_FAPI = "https://testnet.binancefuture.com"
INTERVALS = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h",
             "8h", "12h", "1d", "3d", "1w"}


def _get_json(path: str, params: dict, base: str = FAPI,
              timeout: float = 20.0):
    url = f"{base}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url, headers={"User-Agent": "atomzero-quant-research/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"Binance HTTP {exc.code}: {body}") from exc


def parse_kline(row: list) -> Bar:
    if len(row) < 6:
        raise ValueError("kline row needs at least 6 fields")
    return Bar(
        ts=int(row[0]),
        open=float(row[1]),
        high=float(row[2]),
        low=float(row[3]),
        close=float(row[4]),
        volume=float(row[5]),
    )


def fetch_klines(symbol: str, interval: str, start_ms: int,
                 end_ms: int | None = None, base: str = FAPI,
                 limit: int = 1500, pause_s: float = 0.15):
    if interval not in INTERVALS:
        raise ValueError(f"unsupported interval: {interval}")
    if limit < 1 or limit > 1500:
        raise ValueError("limit must be in [1, 1500]")
    cursor = int(start_ms)
    end = int(end_ms) if end_ms is not None else None
    while True:
        params = {"symbol": symbol.upper(), "interval": interval,
                  "startTime": cursor, "limit": limit}
        if end is not None:
            params["endTime"] = end
        rows = _get_json("/fapi/v1/klines", params, base=base)
        if not rows:
            break
        last_ts = None
        for row in rows:
            bar = parse_kline(row)
            if end is not None and bar.ts >= end:
                return
            if last_ts is not None and bar.ts <= last_ts:
                continue
            last_ts = bar.ts
            yield bar
        if last_ts is None or len(rows) < limit:
            break
        cursor = last_ts + 1
        time.sleep(pause_s)


def fetch_funding_rates(symbol: str, start_ms: int,
                        end_ms: int | None = None, base: str = FAPI,
                        limit: int = 1000, pause_s: float = 0.15):
    cursor = int(start_ms)
    while True:
        params = {"symbol": symbol.upper(), "startTime": cursor,
                  "limit": limit}
        if end_ms is not None:
            params["endTime"] = int(end_ms)
        rows = _get_json("/fapi/v1/fundingRate", params, base=base)
        if not rows:
            break
        for row in rows:
            yield {
                "ts": int(row["fundingTime"]),
                "symbol": row["symbol"],
                "rate": float(row["fundingRate"]),
            }
        if len(rows) < limit:
            break
        cursor = int(rows[-1]["fundingTime"]) + 1
        time.sleep(pause_s)


def save_bars_jsonl(bars, path: str | Path) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for bar in bars:
            handle.write(json.dumps({
                "ts": bar.ts, "open": bar.open, "high": bar.high,
                "low": bar.low, "close": bar.close, "volume": bar.volume,
            }) + "\n")
            count += 1
    return count


def load_bars_jsonl(path: str | Path) -> list[Bar]:
    bars = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        bars.append(Bar(**row))
    return bars


def save_funding_jsonl(events, path: str | Path) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for event in events:
            handle.write(json.dumps(event) + "\n")
            count += 1
    return count


def load_funding_jsonl(path: str | Path) -> list[dict]:
    events = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            events.append(json.loads(line))
    return sorted(events, key=lambda event: int(event["ts"]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="5m", choices=sorted(INTERVALS))
    parser.add_argument("--days", type=float, default=30.0)
    parser.add_argument("--out", default="data/btcusdt_5m.jsonl")
    parser.add_argument("--testnet", action="store_true")
    args = parser.parse_args()
    base = TESTNET_FAPI if args.testnet else FAPI
    end = int(time.time() * 1000)
    start = end - int(args.days * 24 * 3600 * 1000)
    count = save_bars_jsonl(
        fetch_klines(args.symbol, args.interval, start, end, base=base),
        args.out)
    print(json.dumps({"symbol": args.symbol, "interval": args.interval,
                      "bars": count, "out": args.out}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
