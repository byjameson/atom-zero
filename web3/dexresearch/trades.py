"""Read-only sub-minute trade collection from BSC Uniswap-v2 Swap logs.

The public GeckoTerminal ``second`` OHLCV timeframe is paid-only, and one-hour
candles are far too slow for volatile BSC tokens. This module reads the pool's
on-chain ``Swap`` events through JSON-RPC and turns them into 10-second candles.

No wallet, signing or order code.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .chains import BSC
from .evm import _rpc, decode_address, decode_uint
from .ohlcv import Candle

SWAP_V2_TOPIC = (
    "0xd78ad95fa46c994b6551d0da85fc275fe613ce37657fb8d5e3d130840159d822")
INFINITY_CL_MANAGER = "0xa0ffb9c1ce1fe56963b0321b32e7a0302114058b"
SWAP_CL_TOPIC = (
    "0x04206ad2b7c0f463bff3dd4f33c5735b0f2957a351e4f79763a4fa9e775dd237")
SWAP_V3_TOPIC = (
    "0x19b47279256b2a23a1665c810c8d55a1758940ee09377d4f8d26497a3577dc83")
LOG_RPC_URLS = (
    "https://bsc-rpc.publicnode.com",
    "https://1rpc.io/bnb",
    BSC.rpc_url,
)
MAX_BLOCK_SPAN = 1000


@dataclass(frozen=True)
class Swap:
    block: int
    tx_hash: str
    log_index: int
    ts: int
    amount0_in: int
    amount1_in: int
    amount0_out: int
    amount1_out: int
    price: float
    side: str
    quote_volume: float


@dataclass(frozen=True)
class InfinitySwap:
    block: int
    tx_hash: str
    log_index: int
    ts: int
    price: float
    quote_volume: float
    side: str
    amount0: int
    amount1: int
    sqrt_price: int


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rpc_call(method: str, params: list, urls: tuple[str, ...] = LOG_RPC_URLS,
             timeout: float = 20.0):
    last: Exception | None = None
    for url in urls:
        try:
            return _rpc(url, method, params, timeout=timeout)
        except Exception as exc:  # try the next public endpoint
            last = exc
    raise RuntimeError(f"all RPC endpoints failed: {last}")


def latest_block(urls: tuple[str, ...] = LOG_RPC_URLS) -> int:
    return int(rpc_call("eth_blockNumber", [], urls=urls), 16)


def block_timestamp(block: int, cache: dict[int, int] | None = None) -> int:
    if cache is not None and block in cache:
        return cache[block]
    raw = rpc_call("eth_getBlockByNumber", [hex(block), False])
    if not raw:
        raise RuntimeError(f"missing block {block}")
    value = int(raw["timestamp"], 16)
    if cache is not None:
        cache[block] = value
    return value


def block_timestamps(blocks: list[int],
                     urls: tuple[str, ...] = LOG_RPC_URLS,
                     batch_size: int = 100,
                     timeout: float = 30.0) -> dict[int, int]:
    """Fetch many block timestamps in JSON-RPC batches."""
    unique = sorted(set(blocks))
    out: dict[int, int] = {}
    for offset in range(0, len(unique), batch_size):
        chunk = unique[offset:offset + batch_size]
        payload = [
            {"jsonrpc": "2.0", "id": index,
             "method": "eth_getBlockByNumber",
             "params": [hex(block), False]}
            for index, block in enumerate(chunk)
        ]
        last: Exception | None = None
        for url in urls:
            request = urllib.request.Request(
                url, data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json",
                         "User-Agent": "atomzero-dexresearch/0.1"})
            try:
                with urllib.request.urlopen(request, timeout=timeout) as resp:
                    rows = json.loads(resp.read().decode("utf-8"))
            except Exception as exc:
                last = exc
                continue
            if not isinstance(rows, list):
                last = RuntimeError("batch response is not a list")
                continue
            by_id = {row.get("id"): row for row in rows
                     if isinstance(row, dict)}
            for index, block in enumerate(chunk):
                row = by_id.get(index)
                if row and row.get("result"):
                    out[block] = int(row["result"]["timestamp"], 16)
            break
        else:
            raise RuntimeError(f"batch block timestamp failed: {last}")
    return out


def parse_v2_swap(log: dict, ts: int, token0_decimals: int = 18,
                  token1_decimals: int = 18) -> Swap:
    data = str(log.get("data", ""))
    if not data.startswith("0x"):
        raise ValueError("log data must be hex")
    payload = data[2:]
    words = [int(payload[index:index + 64], 16)
             for index in range(0, len(payload), 64)]
    if len(words) != 4:
        raise ValueError("V2 Swap log must contain four uint256 words")
    amount0_in, amount1_in, amount0_out, amount1_out = words
    scale0 = 10 ** token0_decimals
    scale1 = 10 ** token1_decimals
    price = 0.0
    side = "unknown"
    quote_volume = 0.0
    if amount0_in > 0 and amount1_out > 0:
        price = (amount1_out / scale1) / (amount0_in / scale0)
        side = "sell_token0"
        quote_volume = amount1_out / scale1
    elif amount1_in > 0 and amount0_out > 0:
        price = (amount1_in / scale1) / (amount0_out / scale0)
        side = "buy_token0"
        quote_volume = amount1_in / scale1
    return Swap(
        block=int(str(log.get("blockNumber", "0x0")), 16),
        tx_hash=str(log.get("transactionHash", "")),
        log_index=int(str(log.get("logIndex", "0x0")), 16),
        ts=int(ts),
        amount0_in=amount0_in, amount1_in=amount1_in,
        amount0_out=amount0_out, amount1_out=amount1_out,
        price=price, side=side, quote_volume=quote_volume,
    )


def fetch_v2_swaps(pool: str, from_block: int, to_block: int,
                   token0_decimals: int = 18, token1_decimals: int = 18,
                   rpc_urls: tuple[str, ...] = LOG_RPC_URLS,
                   block_cache: dict[int, int] | None = None) -> list[Swap]:
    if to_block < from_block:
        return []
    swaps: list[Swap] = []
    cache = block_cache if block_cache is not None else {}
    start = from_block
    while start <= to_block:
        end = min(start + MAX_BLOCK_SPAN - 1, to_block)
        logs = rpc_call("eth_getLogs", [{
            "address": pool,
            "fromBlock": hex(start),
            "toBlock": hex(end),
            "topics": [SWAP_V2_TOPIC],
        }], urls=rpc_urls)
        for log in logs:
            block = int(str(log.get("blockNumber", "0x0")), 16)
            cache.setdefault(block, 0)
        missing = [block for block, ts in cache.items() if not ts]
        if missing:
            fetched = block_timestamps(missing, urls=rpc_urls)
            for block, ts in fetched.items():
                cache[block] = ts
        for log in logs:
            block = int(str(log.get("blockNumber", "0x0")), 16)
            ts = cache.get(block) or block_timestamp(block, cache)
            swaps.append(parse_v2_swap(log, ts, token0_decimals,
                                       token1_decimals))
        start = end + 1
    swaps.sort(key=lambda item: (item.block, item.log_index))
    return swaps


def pool_tokens(pool: str,
                rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> tuple[str, str, int, int]:
    """Return (token0, token1, decimals0, decimals1) for a V2 pool."""
    def call(to: str, data: str) -> str:
        return rpc_call("eth_call", [{"to": to, "data": data}, "latest"],
                        urls=rpc_urls)

    token0 = decode_address(call(pool, "0x0dfe1681"))
    token1 = decode_address(call(pool, "0xd21220a7"))
    decimals0 = decode_uint(call(token0, "0x313ce567"))
    decimals1 = decode_uint(call(token1, "0x313ce567"))
    return token0, token1, decimals0, decimals1


def onchain_bars(pool: str, base_address: str = "",
                 bar_seconds: int = 10, lookback_blocks: int = 1000,
                 rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> list[Candle]:
    """Build sub-minute candles for a V2 pool, oriented to the base token."""
    if len(pool) != 42 or not pool.startswith("0x"):
        raise ValueError("on-chain bars require a 20-byte V2 pool address")
    token0, token1, decimals0, decimals1 = pool_tokens(pool, rpc_urls)
    latest = latest_block(rpc_urls)
    start = max(0, latest - max(1, lookback_blocks) + 1)
    swaps = fetch_v2_swaps(pool, start, latest,
                           token0_decimals=decimals0,
                           token1_decimals=decimals1,
                           rpc_urls=rpc_urls)
    if not swaps:
        return []
    invert = bool(base_address) and base_address.lower() != token0.lower()
    return build_bars(swaps, interval_s=bar_seconds, invert=invert)


def token_decimals(address: str,
                   rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> int:
    raw = rpc_call("eth_call", [{"to": address, "data": "0x313ce567"},
                                "latest"], urls=rpc_urls)
    return decode_uint(raw)


def parse_cl_swap(log: dict, ts: int, *, invert: bool,
                  quote_is_token1: bool, token0_decimals: int = 18,
                  token1_decimals: int = 18) -> InfinitySwap:
    data = str(log.get("data", ""))
    if not data.startswith("0x"):
        raise ValueError("log data must be hex")
    payload = data[2:]
    words = [int(payload[index:index + 64], 16)
             for index in range(0, len(payload), 64)]
    if len(words) < 7:
        raise ValueError("Infinity Swap log must contain seven words")

    def signed(value: int) -> int:
        return value - 2**256 if value >= 2**255 else value

    amount0 = signed(words[0])
    amount1 = signed(words[1])
    sqrt_price = words[2]
    raw = (sqrt_price / 2**96) ** 2
    raw *= 10 ** (token0_decimals - token1_decimals)
    price = (1.0 / raw) if invert and raw > 0 else raw
    quote_raw = abs(amount1) if quote_is_token1 else abs(amount0)
    quote_decimals = token1_decimals if quote_is_token1 else token0_decimals
    return InfinitySwap(
        block=int(str(log.get("blockNumber", "0x0")), 16),
        tx_hash=str(log.get("transactionHash", "")),
        log_index=int(str(log.get("logIndex", "0x0")), 16),
        ts=int(ts), price=price,
        quote_volume=quote_raw / 10 ** quote_decimals,
        side="buy_currency0" if amount0 < 0 else "sell_currency0",
        amount0=amount0, amount1=amount1, sqrt_price=sqrt_price,
    )


def fetch_cl_swaps(pool_id: str, from_block: int, to_block: int, *,
                   invert: bool, quote_is_token1: bool,
                   token0_decimals: int = 18, token1_decimals: int = 18,
                   rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> list[InfinitySwap]:
    if to_block < from_block:
        return []
    swaps: list[InfinitySwap] = []
    start = from_block
    while start <= to_block:
        end = min(start + MAX_BLOCK_SPAN - 1, to_block)
        logs = rpc_call("eth_getLogs", [{
            "address": INFINITY_CL_MANAGER,
            "fromBlock": hex(start),
            "toBlock": hex(end),
            "topics": [SWAP_CL_TOPIC, pool_id],
        }], urls=rpc_urls)
        timestamps = block_timestamps(
            [int(str(log.get("blockNumber", "0x0")), 16) for log in logs],
            urls=rpc_urls)
        for log in logs:
            block = int(str(log.get("blockNumber", "0x0")), 16)
            swaps.append(parse_cl_swap(
                log, timestamps.get(block, 0), invert=invert,
                quote_is_token1=quote_is_token1,
                token0_decimals=token0_decimals,
                token1_decimals=token1_decimals))
        start = end + 1
    swaps.sort(key=lambda item: (item.block, item.log_index))
    return swaps


def infinity_bars(pool_id: str, base_address: str, quote_address: str,
                  bar_seconds: int = 10, lookback_blocks: int = 1000,
                  rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> list[Candle]:
    """Build sub-minute candles for a PancakeSwap Infinity CL pool."""
    base = base_address.lower()
    quote = quote_address.lower()
    currency0, currency1 = sorted((base, quote), key=lambda a: int(a, 16))
    decimals0 = token_decimals(currency0, rpc_urls)
    decimals1 = token_decimals(currency1, rpc_urls)
    invert = base != currency0
    quote_is_token1 = quote == currency1
    latest = latest_block(rpc_urls)
    start = max(0, latest - max(1, lookback_blocks) + 1)
    swaps = fetch_cl_swaps(
        pool_id, start, latest, invert=invert,
        quote_is_token1=quote_is_token1,
        token0_decimals=decimals0, token1_decimals=decimals1,
        rpc_urls=rpc_urls)
    if not swaps:
        return []
    return build_bars(swaps, interval_s=bar_seconds)


def parse_v3_swap(log: dict, ts: int, *, invert: bool,
                  quote_is_token1: bool, token0_decimals: int = 18,
                  token1_decimals: int = 18) -> InfinitySwap:
    data = str(log.get("data", ""))
    if not data.startswith("0x"):
        raise ValueError("log data must be hex")
    payload = data[2:]
    words = [int(payload[index:index + 64], 16)
             for index in range(0, len(payload), 64)]
    if len(words) < 3:
        raise ValueError("V3 Swap log must contain at least three words")

    def signed(value: int) -> int:
        return value - 2**256 if value >= 2**255 else value

    amount0 = signed(words[0])
    amount1 = signed(words[1])
    sqrt_price = words[2]
    raw = (sqrt_price / 2**96) ** 2
    raw *= 10 ** (token0_decimals - token1_decimals)
    price = (1.0 / raw) if invert and raw > 0 else raw
    quote_raw = abs(amount1) if quote_is_token1 else abs(amount0)
    quote_decimals = token1_decimals if quote_is_token1 else token0_decimals
    return InfinitySwap(
        block=int(str(log.get("blockNumber", "0x0")), 16),
        tx_hash=str(log.get("transactionHash", "")),
        log_index=int(str(log.get("logIndex", "0x0")), 16),
        ts=int(ts), price=price,
        quote_volume=quote_raw / 10 ** quote_decimals,
        side="buy_token0" if amount0 < 0 else "sell_token0",
        amount0=amount0, amount1=amount1, sqrt_price=sqrt_price,
    )


def fetch_v3_swaps(pool: str, from_block: int, to_block: int, *,
                   invert: bool, quote_is_token1: bool,
                   token0_decimals: int = 18, token1_decimals: int = 18,
                   rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> list[InfinitySwap]:
    if to_block < from_block:
        return []
    swaps: list[InfinitySwap] = []
    start = from_block
    while start <= to_block:
        end = min(start + MAX_BLOCK_SPAN - 1, to_block)
        logs = rpc_call("eth_getLogs", [{
            "address": pool,
            "fromBlock": hex(start),
            "toBlock": hex(end),
            "topics": [SWAP_V3_TOPIC],
        }], urls=rpc_urls)
        timestamps = block_timestamps(
            [int(str(log.get("blockNumber", "0x0")), 16) for log in logs],
            urls=rpc_urls)
        for log in logs:
            block = int(str(log.get("blockNumber", "0x0")), 16)
            swaps.append(parse_v3_swap(
                log, timestamps.get(block, 0), invert=invert,
                quote_is_token1=quote_is_token1,
                token0_decimals=token0_decimals,
                token1_decimals=token1_decimals))
        start = end + 1
    swaps.sort(key=lambda item: (item.block, item.log_index))
    return swaps


def v3_bars(pool: str, base_address: str, quote_address: str,
            bar_seconds: int = 10, lookback_blocks: int = 1000,
            rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> list[Candle]:
    token0, token1, decimals0, decimals1 = pool_tokens(pool, rpc_urls)
    invert = bool(base_address) and base_address.lower() != token0.lower()
    quote_is_token1 = quote_address.lower() == token1.lower()
    latest = latest_block(rpc_urls)
    start = max(0, latest - max(1, lookback_blocks) + 1)
    swaps = fetch_v3_swaps(
        pool, start, latest, invert=invert,
        quote_is_token1=quote_is_token1,
        token0_decimals=decimals0, token1_decimals=decimals1,
        rpc_urls=rpc_urls)
    if not swaps:
        return []
    return build_bars(swaps, interval_s=bar_seconds)


def collect_once_v3(pool: str, base_address: str, quote_address: str,
                    out_path: str | Path, state_path: str | Path, *,
                    max_span: int = MAX_BLOCK_SPAN,
                    latest: int | None = None,
                    rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> dict:
    out = Path(out_path)
    state_file = Path(state_path)
    state = _load_state(state_file)
    token0, token1, decimals0, decimals1 = pool_tokens(pool, rpc_urls)
    invert = base_address.lower() != token0.lower()
    quote_is_token1 = quote_address.lower() == token1.lower()
    latest = latest if latest is not None else latest_block(rpc_urls)
    last = int(state.get("last_block", 0) or 0)
    if not last:
        last = max(0, latest - max_span + 1)
    swaps = []
    if latest > last:
        swaps = fetch_v3_swaps(
            pool, last + 1, latest, invert=invert,
            quote_is_token1=quote_is_token1,
            token0_decimals=decimals0, token1_decimals=decimals1,
            rpc_urls=rpc_urls)
        _write_swaps(out, swaps)
        state["last_block"] = latest
        _save_state(state_file, state)
    return {"pool": pool, "from_block": last + 1, "to_block": latest,
            "swaps": len(swaps), "last_block": latest}


def build_bars(swaps: list[Swap], interval_s: int = 10,
               start_ts: int | None = None,
               end_ts: int | None = None,
               invert: bool = False) -> list[Candle]:
    """Aggregate swaps into fixed-width candles, forward-filling quiet bars."""
    if interval_s < 1:
        raise ValueError("interval_s must be >= 1")
    if not swaps:
        return []
    if invert:
        ordered = [Swap(
            block=item.block, tx_hash=item.tx_hash, log_index=item.log_index,
            ts=item.ts, amount0_in=item.amount0_in,
            amount1_in=item.amount1_in, amount0_out=item.amount0_out,
            amount1_out=item.amount1_out,
            price=(1.0 / item.price) if item.price > 0 else 0.0,
            side=item.side, quote_volume=item.quote_volume)
            for item in swaps]
    else:
        ordered = list(swaps)
    ordered.sort(key=lambda item: (item.ts, item.block, item.log_index))
    start = start_ts if start_ts is not None else ordered[0].ts
    end = end_ts if end_ts is not None else ordered[-1].ts
    if end < start:
        return []
    first_bucket = start - start % interval_s
    last_bucket = end - end % interval_s
    buckets: dict[int, list[Swap]] = {}
    for swap in ordered:
        bucket = swap.ts - swap.ts % interval_s
        if bucket < first_bucket or bucket > last_bucket:
            continue
        buckets.setdefault(bucket, []).append(swap)
    bars: list[Candle] = []
    last_close = ordered[0].price
    bucket = first_bucket
    while bucket <= last_bucket:
        rows = buckets.get(bucket)
        if rows:
            prices = [row.price for row in rows if row.price > 0]
            if prices:
                close = prices[-1]
                bars.append(Candle(
                    ts=bucket,
                    open=prices[0],
                    high=max(prices),
                    low=min(prices),
                    close=close,
                    volume=sum(row.quote_volume for row in rows),
                ))
                last_close = close
            else:
                bars.append(Candle(bucket, last_close, last_close,
                                   last_close, last_close, 0.0))
        else:
            bars.append(Candle(bucket, last_close, last_close,
                               last_close, last_close, 0.0))
        bucket += interval_s
    return bars


def infinity_meta(base_address: str, quote_address: str,
                  rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> dict:
    base = base_address.lower()
    quote = quote_address.lower()
    currency0, currency1 = sorted((base, quote), key=lambda a: int(a, 16))
    return {
        "currency0": currency0,
        "currency1": currency1,
        "decimals0": token_decimals(currency0, rpc_urls),
        "decimals1": token_decimals(currency1, rpc_urls),
        "invert": base != currency0,
        "quote_is_token1": quote == currency1,
    }


def collect_once_v2(pool: str, out_path: str | Path,
                    state_path: str | Path, *,
                    token0_decimals: int = 18,
                    token1_decimals: int = 18,
                    invert: bool = False,
                    max_span: int = MAX_BLOCK_SPAN,
                    latest: int | None = None,
                    rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> dict:
    out = Path(out_path)
    state_file = Path(state_path)
    state = _load_state(state_file)
    latest = latest if latest is not None else latest_block(rpc_urls)
    last = int(state.get("last_block", 0) or 0)
    if not last:
        last = max(0, latest - max_span + 1)
    swaps = []
    if latest > last:
        swaps = fetch_v2_swaps(
            pool, last + 1, latest, token0_decimals=token0_decimals,
            token1_decimals=token1_decimals, rpc_urls=rpc_urls)
        if invert:
            swaps = [Swap(
                block=item.block, tx_hash=item.tx_hash,
                log_index=item.log_index, ts=item.ts,
                amount0_in=item.amount0_in, amount1_in=item.amount1_in,
                amount0_out=item.amount0_out, amount1_out=item.amount1_out,
                price=(1.0 / item.price) if item.price > 0 else 0.0,
                side=item.side, quote_volume=item.quote_volume)
                for item in swaps]
        _write_swaps(out, swaps)
        state["last_block"] = latest
        _save_state(state_file, state)
    return {"pool": pool, "from_block": last + 1, "to_block": latest,
            "swaps": len(swaps), "last_block": latest}


def collect_once_cl(pool_id: str, base_address: str, quote_address: str,
                    out_path: str | Path, state_path: str | Path, *,
                    max_span: int = MAX_BLOCK_SPAN,
                    meta: dict | None = None,
                    latest: int | None = None,
                    rpc_urls: tuple[str, ...] = LOG_RPC_URLS) -> dict:
    out = Path(out_path)
    state_file = Path(state_path)
    state = _load_state(state_file)
    meta = meta or infinity_meta(base_address, quote_address, rpc_urls)
    latest = latest if latest is not None else latest_block(rpc_urls)
    last = int(state.get("last_block", 0) or 0)
    if not last:
        last = max(0, latest - max_span + 1)
    swaps = []
    if latest > last:
        swaps = fetch_cl_swaps(
            pool_id, last + 1, latest, invert=meta["invert"],
            quote_is_token1=meta["quote_is_token1"],
            token0_decimals=meta["decimals0"],
            token1_decimals=meta["decimals1"], rpc_urls=rpc_urls)
        _write_swaps(out, swaps)
        state["last_block"] = latest
        _save_state(state_file, state)
    return {"pool": pool_id, "from_block": last + 1, "to_block": latest,
            "swaps": len(swaps), "last_block": latest}


def read_swaps(path: str | Path) -> list:
    target = Path(path)
    if not target.is_file():
        return []
    rows = []
    for line in target.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        if "sqrt_price" in payload:
            rows.append(InfinitySwap(
                block=int(payload["block"]), tx_hash=str(payload["tx_hash"]),
                log_index=int(payload["log_index"]), ts=int(payload["ts"]),
                price=float(payload["price"]),
                quote_volume=float(payload["quote_volume"]),
                side=str(payload["side"]), amount0=int(payload["amount0"]),
                amount1=int(payload["amount1"]),
                sqrt_price=int(payload["sqrt_price"])))
        else:
            rows.append(Swap(
                block=int(payload["block"]), tx_hash=str(payload["tx_hash"]),
                log_index=int(payload["log_index"]), ts=int(payload["ts"]),
                amount0_in=int(payload["amount0_in"]),
                amount1_in=int(payload["amount1_in"]),
                amount0_out=int(payload["amount0_out"]),
                amount1_out=int(payload["amount1_out"]),
                price=float(payload["price"]), side=str(payload["side"]),
                quote_volume=float(payload["quote_volume"])))
    return rows


def _write_swaps(path: Path, swaps: list[Swap]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        for swap in swaps:
            handle.write(json.dumps(asdict(swap), sort_keys=True) + "\n")


def _load_state(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def collect_v2_swaps(pool: str, out_path: str | Path,
                     state_path: str | Path, *,
                     token0_decimals: int = 18,
                     token1_decimals: int = 18,
                     iterations: int = 1,
                     interval_s: float = 10.0,
                     max_span: int = MAX_BLOCK_SPAN,
                     rpc_urls: tuple[str, ...] = LOG_RPC_URLS,
                     print_fn=print) -> int:
    """Collect new swaps; ``iterations < 0`` runs until interrupted."""
    out = Path(out_path)
    state_file = Path(state_path)
    state = _load_state(state_file)
    cache: dict[int, int] = {}
    index = 0
    while iterations < 0 or index < iterations:
        latest = latest_block(rpc_urls)
        last = int(state.get("last_block", 0) or 0)
        if not last:
            last = max(0, latest - max_span + 1)
        if latest > last:
            swaps = fetch_v2_swaps(
                pool, last + 1, latest,
                token0_decimals=token0_decimals,
                token1_decimals=token1_decimals,
                rpc_urls=rpc_urls, block_cache=cache)
            _write_swaps(out, swaps)
            state["last_block"] = latest
            _save_state(state_file, state)
            print_fn(json.dumps({
                "at": now(), "pool": pool, "from_block": last + 1,
                "to_block": latest, "swaps": len(swaps),
                "last_block": latest,
            }), flush=True)
        else:
            print_fn(json.dumps({"at": now(), "pool": pool,
                                 "last_block": latest,
                                 "swaps": 0}), flush=True)
        index += 1
        if iterations < 0 or index < iterations:
            time.sleep(max(0.0, interval_s))
    return 0
