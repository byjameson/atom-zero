"""Sub-minute trade collection: V2 swap parsing, bars and RPC fallback."""
from __future__ import annotations

from dexresearch import trades


def word(value: int) -> str:
    return f"{value:064x}"


def swap_log(amount0_in: int, amount1_in: int, amount0_out: int,
             amount1_out: int, block: int = 16, index: int = 1) -> dict:
    return {
        "blockNumber": hex(block), "transactionHash": "0x" + "a" * 64,
        "logIndex": hex(index),
        "data": "0x" + "".join(word(value) for value in (
            amount0_in, amount1_in, amount0_out, amount1_out)),
    }


def test_parse_v2_swap_sell_token0() -> None:
    swap = trades.parse_v2_swap(
        swap_log(10**18, 0, 0, 560 * 10**18), ts=100)
    assert swap.price == 560.0
    assert swap.side == "sell_token0"
    assert swap.quote_volume == 560.0


def test_parse_v2_swap_buy_token0() -> None:
    swap = trades.parse_v2_swap(
        swap_log(0, 560 * 10**18, 10**18, 0), ts=100)
    assert swap.price == 560.0
    assert swap.side == "buy_token0"


def test_parse_rejects_bad_data() -> None:
    try:
        trades.parse_v2_swap({"data": "0x1234"}, ts=1)
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_build_bars_aggregates_and_forward_fills() -> None:
    swaps = [
        trades.Swap(1, "0xa", 0, 100, 1, 0, 0, 1, 10.0, "sell_token0", 1.0),
        trades.Swap(2, "0xb", 0, 105, 1, 0, 0, 1, 11.0, "sell_token0", 2.0),
        trades.Swap(3, "0xc", 0, 125, 1, 0, 0, 1, 12.0, "sell_token0", 3.0),
    ]
    bars = trades.build_bars(swaps, interval_s=10)
    assert [bar.ts for bar in bars] == [100, 110, 120]
    assert bars[0].open == 10.0
    assert bars[0].high == 11.0
    assert bars[0].close == 11.0
    assert bars[0].volume == 3.0
    assert bars[1].close == 11.0
    assert bars[1].volume == 0.0
    assert bars[2].close == 12.0


def test_build_bars_empty() -> None:
    assert trades.build_bars([], interval_s=10) == []


def test_rpc_call_falls_back(monkeypatch) -> None:
    calls = []

    def fake(url, method, params, timeout=20.0):
        calls.append(url)
        if url == "first":
            raise RuntimeError("down")
        return "0x10"

    monkeypatch.setattr(trades, "_rpc", fake)
    result = trades.rpc_call("eth_blockNumber", [], urls=("first", "second"))
    assert result == "0x10"
    assert calls == ["first", "second"]


def test_fetch_v2_swaps_reads_logs(monkeypatch) -> None:
    def fake(method, params, urls=None, timeout=20.0):
        if method == "eth_getLogs":
            return [swap_log(10**18, 0, 0, 560 * 10**18)]
        if method == "eth_getBlockByNumber":
            return {"timestamp": hex(123)}
        raise AssertionError(method)

    monkeypatch.setattr(trades, "rpc_call", fake)
    monkeypatch.setattr(trades, "block_timestamps",
                        lambda blocks, **kwargs: {block: 123 for block in blocks})
    swaps = trades.fetch_v2_swaps("0xpool", 10, 20)
    assert len(swaps) == 1
    assert swaps[0].ts == 123
    assert swaps[0].price == 560.0


def test_onchain_bars_orients_to_base_token(monkeypatch) -> None:
    swaps = [
        trades.Swap(1, "0xa", 0, 100, 1, 0, 0, 1, 2.0, "sell_token0", 1.0),
        trades.Swap(2, "0xb", 0, 110, 1, 0, 0, 1, 4.0, "sell_token0", 1.0),
    ]
    monkeypatch.setattr(trades, "pool_tokens",
                        lambda *args, **kwargs: ("0x" + "1" * 40,
                                                 "0x" + "2" * 40, 18, 18))
    monkeypatch.setattr(trades, "latest_block", lambda *args, **kwargs: 100)
    monkeypatch.setattr(trades, "fetch_v2_swaps",
                        lambda *args, **kwargs: swaps)
    bars = trades.onchain_bars("0x" + "a" * 40,
                               "0x" + "2" * 40, bar_seconds=10)
    assert [bar.close for bar in bars] == [0.5, 0.25]


def cl_log(amount0: int, amount1: int, price: float) -> dict:
    sqrt_price = int(price ** 0.5 * 2**96)
    words = [
        amount0 % 2**256, amount1 % 2**256, sqrt_price,
        0, 0, 3000, 0,
    ]
    return {
        "blockNumber": "0x10", "transactionHash": "0x" + "b" * 64,
        "logIndex": "0x2",
        "data": "0x" + "".join(word(value) for value in words),
    }


def test_parse_cl_swap_price_and_volume() -> None:
    swap = trades.parse_cl_swap(
        cl_log(-10**18, 142 * 10**14, 0.0142), ts=100,
        invert=False, quote_is_token1=True)
    assert abs(swap.price - 0.0142) < 1e-9
    assert abs(swap.quote_volume - 0.0142) < 1e-9
    assert swap.amount0 < 0


def test_infinity_bars_uses_pool_manager(monkeypatch) -> None:
    swaps = [
        trades.InfinitySwap(1, "0xa", 0, 100, 10.0, 1.0, "buy", 1, 1, 1),
        trades.InfinitySwap(2, "0xb", 0, 110, 11.0, 2.0, "buy", 1, 1, 1),
    ]
    monkeypatch.setattr(trades, "token_decimals",
                        lambda *args, **kwargs: 18)
    monkeypatch.setattr(trades, "latest_block", lambda *args, **kwargs: 100)
    monkeypatch.setattr(trades, "fetch_cl_swaps",
                        lambda *args, **kwargs: swaps)
    bars = trades.infinity_bars("0x" + "9" * 64, "0x" + "1" * 40,
                                "0x" + "2" * 40, bar_seconds=10)
    assert [bar.close for bar in bars] == [10.0, 11.0]


def v3_log(amount0: int, amount1: int, price: float) -> dict:
    sqrt_price = int(price ** 0.5 * 2**96)
    words = [amount0 % 2**256, amount1 % 2**256, sqrt_price,
             0, 0, 0, 0]
    return {
        "blockNumber": "0x10", "transactionHash": "0x" + "c" * 64,
        "logIndex": "0x3",
        "data": "0x" + "".join(word(value) for value in words),
    }


def test_parse_v3_swap_price_and_volume() -> None:
    swap = trades.parse_v3_swap(
        v3_log(-10**18, 142 * 10**14, 0.0142), ts=100,
        invert=False, quote_is_token1=True)
    assert abs(swap.price - 0.0142) < 1e-9
    assert abs(swap.quote_volume - 0.0142) < 1e-9


def test_v3_bars_uses_pool_contract(monkeypatch) -> None:
    swaps = [
        trades.InfinitySwap(1, "0xa", 0, 100, 10.0, 1.0, "buy", 1, 1, 1),
        trades.InfinitySwap(2, "0xb", 0, 110, 11.0, 2.0, "buy", 1, 1, 1),
    ]
    monkeypatch.setattr(trades, "pool_tokens",
                        lambda *args, **kwargs: ("0x" + "1" * 40,
                                                 "0x" + "2" * 40, 18, 18))
    monkeypatch.setattr(trades, "latest_block", lambda *args, **kwargs: 100)
    monkeypatch.setattr(trades, "fetch_v3_swaps",
                        lambda *args, **kwargs: swaps)
    bars = trades.v3_bars("0x" + "3" * 40, "0x" + "1" * 40,
                          "0x" + "2" * 40, bar_seconds=10)
    assert [bar.close for bar in bars] == [10.0, 11.0]

