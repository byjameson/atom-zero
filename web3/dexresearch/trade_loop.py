"""Forward 10-second collection and validation loop for BSC pools.

Collects V2 or PancakeSwap Infinity CL swaps, builds 10s bars, runs a rolling
non-overlapping walk-forward, keeps a 10s registry and updates the paper book.
Read-only: no wallet, signing or live orders.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .loop import load_registry, save_registry
from .paper_book import PaperBook, update_pool
from .portfolio import apply_allocations, select_allocations
from .token_scan import walkforward_candles
from .trades import (build_bars, collect_once_cl, collect_once_v2,
                     collect_once_v3, infinity_meta, latest_block,
                     read_swaps)
from .trailing import (TrailingConfig, run_trailing,
                       summarize_trailing)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WATCHLIST = ROOT / "research/watchlist_10s.json"
DEFAULT_REGISTRY = ROOT / "research/registry_10s.json"
DEFAULT_PAPER = ROOT / "data/paper_10s.json"
DEFAULT_DATA = ROOT / "data/trades/10s"
DEFAULT_STATUS = ROOT / "research/trade_loop_status.json"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slug(pool: str) -> str:
    return pool.removeprefix("0x")[:20]


def load_watchlist(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    pools = data.get("pools", data) if isinstance(data, dict) else data
    if not isinstance(pools, list):
        raise ValueError("watchlist must contain a list of pools")
    return [item for item in pools if item.get("pool")]


def collect(item: dict, data_dir: Path, *, latest: int | None = None,
            meta: dict | None = None) -> dict:
    pool = item["pool"]
    out = data_dir / f"{slug(pool)}.jsonl"
    state = data_dir / f"{slug(pool)}.state.json"
    if item.get("kind") == "infinity":
        return collect_once_cl(
            pool, item["base_address"], item["quote_address"],
            out, state, meta=meta, latest=latest,
            max_span=int(item.get("max_span", 1000)))
    if item.get("kind") == "v3":
        return collect_once_v3(
            pool, item["base_address"], item["quote_address"],
            out, state, latest=latest,
            max_span=int(item.get("max_span", 1000)))
    return collect_once_v2(
        pool, out, state, invert=bool(item.get("invert")),
        latest=latest, max_span=int(item.get("max_span", 1000)))


def candles_for(item: dict, data_dir: Path, bar_seconds: int) -> list:
    path = data_dir / f"{slug(item['pool'])}.jsonl"
    return build_bars(read_swaps(path), interval_s=bar_seconds)


def config_for(item: dict, overlay: dict | None = None) -> TrailingConfig:
    values = {
        "initial_equity": 10_000.0,
        "position_fraction": 0.2,
        "lookback": int(item.get("lookback", 5)),
        "trail_pct": float(item.get("trail_pct", 0.3)),
        "hard_stop_pct": float(item.get("hard_stop_pct", 0.2)),
        "fee_bps": float(item.get("fee_bps", 10.0)),
        "slippage_bps": float(item.get("slippage_bps", 10.0)),
        "split": 0.7,
        "entry_mode": str(item.get("entry_mode", "breakout")),
        "volume_mult": float(item.get("volume_mult", 0.0)),
        "dip_pct": float(item.get("dip_pct", 5.0)),
    }
    if overlay:
        values.update(overlay)
    return TrailingConfig(**values)


def validate(item: dict, bars: list, registry: dict, *,
             bar_seconds: int, test_bars: int, step_bars: int) -> dict:
    key = item["pool"]
    entry = registry["candidates"].get(key, {
        "pool": key, "name": item.get("name", key),
        "base_address": item.get("base_address", ""),
        "quote_address": item.get("quote_address", ""),
        "dex": item.get("dex", ""),
        "first_seen": now(),
    })
    entry.update({
        "name": item.get("name", entry.get("name", key)),
        "base_address": item.get("base_address", ""),
        "quote_address": item.get("quote_address", ""),
        "dex": item.get("dex", ""),
        "security_ok": bool(item.get("security_ok", True)),
        "last_seen": now(),
        "bar_seconds": bar_seconds,
    })
    if len(bars) < test_bars + 10:
        entry.update({
            "status": "collecting",
            "bars": len(bars),
            "validation": {"bars": len(bars),
                           "need": test_bars + 10},
        })
        registry["candidates"][key] = entry
        return entry
    cfg = config_for(item)
    try:
        wf = walkforward_candles(key, bars, cfg, test_bars=test_bars,
                                 step_bars=step_bars)
        metrics = summarize_trailing(run_trailing(bars, cfg))
        status = "paper" if wf.passed else "rejected"
        entry.update({
            "status": status,
            "bars": len(bars),
            "metrics": metrics,
            "validation": asdict(wf),
        })
    except Exception as exc:
        entry.update({
            "status": "watch",
            "bars": len(bars),
            "validation": {"error": f"{type(exc).__name__}: {str(exc)[:120]}"},
        })
    registry["candidates"][key] = entry
    return entry


def run(watchlist_path: Path, registry_path: Path, paper_path: Path,
        data_dir: Path, status_path: Path, *,
        minutes: float = 0.0, collect_seconds: float = 10.0,
        validate_seconds: float = 300.0, bar_seconds: int = 10,
        test_bars: int = 360, step_bars: int = 180,
        max_positions: int = 2, per_position: float = 0.25,
        max_gross: float = 0.5) -> int:
    pools = load_watchlist(watchlist_path)
    if not pools:
        raise SystemExit("watchlist is empty")
    data_dir.mkdir(parents=True, exist_ok=True)
    registry = load_registry(registry_path)
    book = PaperBook.load(paper_path)
    metas = {}
    for item in pools:
        if item.get("kind") == "infinity":
            metas[item["pool"]] = infinity_meta(
                item["base_address"], item["quote_address"])
    started = time.time()
    last_validate = 0.0
    cycles = 0
    while minutes <= 0 or (time.time() - started) < minutes * 60:
        cycle_started = time.time()
        latest = latest_block()
        results = []
        errors = {}
        for item in pools:
            try:
                results.append(collect(
                    item, data_dir, latest=latest,
                    meta=metas.get(item["pool"])))
            except Exception as exc:
                errors[item["pool"]] = f"{type(exc).__name__}: {str(exc)[:120]}"
        if (not last_validate
                or time.time() - last_validate >= validate_seconds):
            for item in pools:
                try:
                    bars = candles_for(item, data_dir, bar_seconds)
                    validate(item, bars, registry,
                             bar_seconds=bar_seconds, test_bars=test_bars,
                             step_bars=step_bars)
                except Exception as exc:
                    errors[item["pool"]] = (
                        f"validate {type(exc).__name__}: {str(exc)[:120]}")
            allocations = select_allocations(
                registry, max_positions=max_positions,
                per_position=per_position, max_gross=max_gross)
            apply_allocations(book, allocations)
            for item in pools:
                key = item["pool"]
                entry = registry["candidates"].get(key, {})
                if entry.get("status") != "paper" and key not in book.positions:
                    continue
                try:
                    bars = candles_for(item, data_dir, bar_seconds)
                    if len(bars) < 10:
                        continue
                    cfg = config_for(item)
                    update_pool(
                        book, key, str(item.get("base_symbol") or key),
                        bars, lookback=cfg.lookback, trail_pct=cfg.trail_pct,
                        hard_stop_pct=cfg.hard_stop_pct,
                        fee_bps=cfg.fee_bps, slippage_bps=cfg.slippage_bps,
                        entry_mode=cfg.entry_mode,
                        volume_mult=cfg.volume_mult, dip_pct=cfg.dip_pct)
                except Exception as exc:
                    errors[key] = f"paper {type(exc).__name__}: {str(exc)[:120]}"
            book.save(paper_path)
            save_registry(registry_path, registry)
            last_validate = time.time()
        cycles += 1
        status = {
            "updated": now(),
            "cycles": cycles,
            "latest_block": latest,
            "pools": len(pools),
            "errors": errors,
            "collect": results,
            "paper_equity": round(book.equity, 4),
            "paper_trades": len(book.trades),
            "paper_positions": len(book.positions),
            "registry": str(registry_path),
        }
        tmp = status_path.with_suffix(status_path.suffix + ".tmp")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
        tmp.replace(status_path)
        print(json.dumps({k: status[k] for k in (
            "updated", "cycles", "latest_block", "errors",
            "paper_equity", "paper_trades")}), flush=True)
        elapsed = time.time() - cycle_started
        sleep_for = max(0.0, collect_seconds - elapsed)
        if minutes > 0:
            sleep_for = min(sleep_for,
                            max(0.0, minutes * 60 - (time.time() - started)))
        if sleep_for > 0:
            time.sleep(sleep_for)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watchlist", default=str(DEFAULT_WATCHLIST))
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--paper-state", default=str(DEFAULT_PAPER))
    parser.add_argument("--data-dir", default=str(DEFAULT_DATA))
    parser.add_argument("--status", default=str(DEFAULT_STATUS))
    parser.add_argument("--minutes", type=float, default=0.0,
                        help="0 = run until interrupted")
    parser.add_argument("--collect-seconds", type=float, default=10.0)
    parser.add_argument("--validate-seconds", type=float, default=300.0)
    parser.add_argument("--bar-seconds", type=int, default=10)
    parser.add_argument("--test-bars", type=int, default=360)
    parser.add_argument("--step-bars", type=int, default=180)
    parser.add_argument("--max-positions", type=int, default=2)
    parser.add_argument("--per-position", type=float, default=0.25)
    parser.add_argument("--max-gross", type=float, default=0.5)
    args = parser.parse_args()
    return run(
        Path(args.watchlist), Path(args.registry), Path(args.paper_state),
        Path(args.data_dir), Path(args.status),
        minutes=args.minutes, collect_seconds=args.collect_seconds,
        validate_seconds=args.validate_seconds,
        bar_seconds=args.bar_seconds, test_bars=args.test_bars,
        step_bars=args.step_bars, max_positions=args.max_positions,
        per_position=args.per_position, max_gross=args.max_gross)


if __name__ == "__main__":
    raise SystemExit(main())
