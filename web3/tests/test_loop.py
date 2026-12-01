"""Research loop: registry status transitions and forward book start."""
from __future__ import annotations

import json

from dexresearch import loop
from dexresearch.ohlcv import Candle
from dexresearch.token_scan import TokenScan, WalkForwardResult
from dexresearch.trending import TrendingPool


def pool(name: str, address: str) -> TrendingPool:
    return TrendingPool(f"{name} / USDT", address, "pancake", name, "0x" + "b" * 40,
                        "USDT", 1.0, 2_000_000, 5_000_000, 10, 10, 10, 30,
                        1000, 900, 10_000_000)


def scan(name: str, address: str, passed: bool, safe: bool = True) -> TokenScan:
    metrics = {"trades": 6, "return_pct": 3.0, "profit_factor": 1.5,
               "max_drawdown_pct": 4.0} if passed else {}
    return TokenScan(pool(name, address), safe,
                     [] if safe else ["mintable"], metrics, passed)


def test_loop_registers_paper_watch_and_rejected(monkeypatch, tmp_path) -> None:
    good = scan("GOOD", "0x" + "1" * 40, True)
    weak = scan("WEAK", "0x" + "2" * 40, False)
    unsafe = scan("UNSAFE", "0x" + "3" * 40, False, safe=False)

    monkeypatch.setattr(loop, "fetch_trending_bsc", lambda **kwargs: [])
    monkeypatch.setattr(loop, "scan_pools",
                        lambda *args, **kwargs: [good, weak, unsafe])
    monkeypatch.setattr(
        loop, "walkforward_pool",
        lambda *args, **kwargs: WalkForwardResult(
            good.pool.address, [], 3, 20, 1.0, 4.0, True))
    monkeypatch.setattr(
        loop, "fetch_ohlcv_history",
        lambda *args, **kwargs: [Candle(1_700_000_000, 1, 1, 1, 1, 1)])

    registry_path = tmp_path / "registry.json"
    paper_path = tmp_path / "paper.json"
    summary = loop.run_once("24h", top=3, pages=1,
                            registry_path=registry_path,
                            paper_path=paper_path)

    assert summary["scanned"] == 3
    assert summary["paper"] == 1
    assert summary["watch"] == 1
    assert summary["rejected"] == 1
    assert summary["paper_equity"] == 10_000.0

    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    assert registry["candidates"][good.pool.address]["status"] == "paper"
    assert registry["candidates"][weak.pool.address]["status"] == "watch"
    assert registry["candidates"][unsafe.pool.address]["status"] == "rejected"

    book = json.loads(paper_path.read_text(encoding="utf-8"))
    assert book["last_ts"][good.pool.address] == 1_700_000_000
    assert book["positions"] == {}


def test_loop_updates_existing_forward_book(monkeypatch, tmp_path) -> None:
    good = scan("GOOD", "0x" + "4" * 40, True)
    monkeypatch.setattr(loop, "fetch_trending_bsc", lambda **kwargs: [])
    monkeypatch.setattr(loop, "scan_pools", lambda *args, **kwargs: [good])
    monkeypatch.setattr(
        loop, "walkforward_pool",
        lambda *args, **kwargs: WalkForwardResult(
            good.pool.address, [], 3, 20, 1.0, 4.0, True))
    monkeypatch.setattr(
        loop, "fetch_ohlcv_history",
        lambda *args, **kwargs: [Candle(1_700_000_100, 1, 1, 1, 1, 1)])
    calls = []
    monkeypatch.setattr(loop, "update_pool",
                        lambda *args, **kwargs: calls.append(args[1]))

    paper_path = tmp_path / "paper.json"
    paper_path.write_text(json.dumps({
        "equity": 10_000.0, "position_fraction": 0.1, "positions": {},
        "trades": [], "last_ts": {good.pool.address: 1_700_000_000},
    }), encoding="utf-8")

    loop.run_once("6h", top=1, pages=1,
                  registry_path=tmp_path / "registry.json",
                  paper_path=paper_path)
    assert calls == [good.pool.address]


def test_loop_handles_unsafe_first(monkeypatch, tmp_path) -> None:
    unsafe = scan("UNSAFE", "0x" + "6" * 40, False, safe=False)
    monkeypatch.setattr(loop, "fetch_trending_bsc", lambda **kwargs: [])
    monkeypatch.setattr(loop, "scan_pools", lambda *args, **kwargs: [unsafe])
    summary = loop.run_once("1h", top=1, pages=1,
                            registry_path=tmp_path / "registry.json",
                            paper_path=tmp_path / "paper.json")
    assert summary["rejected"] == 1
    registry = json.loads((tmp_path / "registry.json").read_text(
        encoding="utf-8"))
    assert registry["candidates"][unsafe.pool.address]["status"] == "rejected"


def test_update_paper_book_keeps_open_position(monkeypatch, tmp_path) -> None:
    key = "0x" + "5" * 40
    registry = {"candidates": {key: {"name": "OPEN / USDT",
                                     "status": "rejected"}}}
    book = loop.PaperBook(equity=1000.0, positions={key: {"entry": 1.0}},
                          last_ts={key: 1_700_000_000})
    monkeypatch.setattr(
        loop, "fetch_ohlcv_history",
        lambda *args, **kwargs: [Candle(1_700_000_100, 1, 1, 1, 1, 1)])
    calls = []
    monkeypatch.setattr(loop, "update_pool",
                        lambda *args, **kwargs: calls.append(args[1]))

    updated = loop.update_paper_book(registry, book, tmp_path / "paper.json")
    assert updated == [key]
    assert calls == [key]
