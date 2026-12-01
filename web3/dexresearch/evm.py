"""Minimal read-only EVM JSON-RPC calls for Uniswap-v2-style pools."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from .v2 import V2Pool

GET_PAIR = "0xe6a43905"
GET_RESERVES = "0x0902f1ac"
TOKEN0 = "0x0dfe1681"
TOKEN1 = "0xd21220a7"
GET_AMOUNTS_OUT = "0xd06ca61f"


def _rpc(url: str, method: str, params: list, timeout: float = 20.0):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                          "params": params}).encode()
    request = urllib.request.Request(
        url, data=payload,
        headers={"Content-Type": "application/json",
                 "User-Agent": "atomzero-dexresearch/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(f"RPC HTTP {exc.code}: {body}") from exc
    if "error" in data:
        raise RuntimeError(f"RPC error: {data['error']}")
    return data["result"]


def eth_call(url: str, to: str, data: str) -> str:
    return _rpc(url, "eth_call", [{"to": to, "data": data}, "latest"])


def encode_address(address: str) -> str:
    clean = address.lower().removeprefix("0x")
    if len(clean) != 40 or any(c not in "0123456789abcdef" for c in clean):
        raise ValueError(f"invalid address: {address}")
    return clean.rjust(64, "0")


def decode_address(word: str) -> str:
    clean = word.removeprefix("0x")
    if len(clean) < 64:
        raise ValueError("word too short")
    return "0x" + clean[-40:].lower()


def decode_uint(word: str) -> int:
    clean = word.removeprefix("0x")
    if len(clean) < 64:
        raise ValueError("word too short")
    return int(clean[:64], 16)


def encode_uint(value: int) -> str:
    if value < 0:
        raise ValueError("uint must be >= 0")
    return f"{value:064x}"


def encode_router_quote(amount_in: int, path: list[str]) -> str:
    if amount_in <= 0:
        raise ValueError("amount_in must be positive")
    if len(path) < 2:
        raise ValueError("path needs at least two tokens")
    tail = encode_uint(len(path)) + "".join(encode_address(token) for token in path)
    # head: amount, offset=0x40; tail: length, addresses
    return GET_AMOUNTS_OUT + encode_uint(amount_in) + encode_uint(64) + tail


def decode_uint_array(word: str) -> list[int]:
    clean = word.removeprefix("0x")
    if len(clean) < 128:
        raise ValueError("array return too short")
    offset = int(clean[0:64], 16) * 2
    length = int(clean[offset:offset + 64], 16)
    values = []
    cursor = offset + 64
    for _ in range(length):
        values.append(int(clean[cursor:cursor + 64], 16))
        cursor += 64
    return values


def router_quote(url: str, router: str, amount_in: int,
                 path: list[str]) -> list[int]:
    data = encode_router_quote(amount_in, path)
    return decode_uint_array(eth_call(url, router, data))


def get_pair(url: str, factory: str, token0: str, token1: str) -> str:
    data = GET_PAIR + encode_address(token0) + encode_address(token1)
    word = eth_call(url, factory, data)
    pair = decode_address(word)
    if int(pair, 16) == 0:
        raise RuntimeError("pair does not exist")
    return pair


def get_reserves(url: str, pair: str) -> tuple[int, int, int]:
    word = eth_call(url, pair, GET_RESERVES)
    clean = word.removeprefix("0x")
    if len(clean) < 192:
        raise ValueError("getReserves returned short data")
    return (int(clean[0:64], 16), int(clean[64:128], 16),
            int(clean[128:192], 16))


def get_token0(url: str, pair: str) -> str:
    return decode_address(eth_call(url, pair, TOKEN0))


def get_token1(url: str, pair: str) -> str:
    return decode_address(eth_call(url, pair, TOKEN1))


def fetch_v2_pool(url: str, factory: str, token0: str, token1: str,
                  symbol0: str, symbol1: str, fee_bps: float,
                  decimals0: int = 18,
                  decimals1: int = 18) -> tuple[V2Pool, str]:
    pair = get_pair(url, factory, token0, token1)
    actual0 = get_token0(url, pair)
    actual1 = get_token1(url, pair)
    r0, r1, _ = get_reserves(url, pair)
    if actual0 == token0.lower():
        pool = V2Pool(symbol0, symbol1, r0 / 10 ** decimals0,
                      r1 / 10 ** decimals1, fee_bps, decimals0, decimals1)
    else:
        pool = V2Pool(symbol0, symbol1, r1 / 10 ** decimals1,
                      r0 / 10 ** decimals0, fee_bps, decimals1, decimals0)
    return pool, pair
