"""Local research loop: scan -> security -> trailing -> walk-forward -> registry.

This is a paper-only loop. It never signs or submits an order.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .newpools import fetch_new_pools_bsc, screen_new_pools
from .ohlcv import fetch_ohlcv_history
from .paper_book import PaperBook, update_pool
from .token_scan import scan_pools, walkforward_pool
from .trades import infinity_bars, onchain_bars, v3_bars
from .trailing import TrailingConfig
from .trending import fetch_trending_bsc, screen_pools

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "research/registry.json"
DEFAULT_PAPER = ROOT / "data/paper_forward.json"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_registry(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"created": now(), "updated": now(), "candidates": {}}


def save_registry(path: Path, registry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    registry["updated"] = now()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _symbol(name: str) -> str:
    return name.split("/")[0].strip()


def update_paper_book(registry: dict, book: PaperBook, paper_path: Path,
                      pages: int = 3, bar_seconds: int = 0) -> list[str]:
    """Update every paper candidate and any pool with an open position."""
    updated: list[str] = []
    for key, entry in registry["candidates"].items():
        if entry.get("status") != "paper" and key not in book.positions:
            continue
        try:
            if (bar_seconds > 0 and len(key) == 66
                    and "infinity" in str(entry.get("dex") or "").lower()
                    and entry.get("quote_address")):
                candles = infinity_bars(
                    key, str(entry.get("base_address") or ""),
                    str(entry.get("quote_address") or ""),
                    bar_seconds=bar_seconds)
            elif (bar_seconds > 0 and len(key) == 42
                    and "v3" in str(entry.get("dex") or "").lower()
                    and entry.get("quote_address")):
                candles = v3_bars(
                    key, str(entry.get("base_address") or ""),
                    str(entry.get("quote_address") or ""),
                    bar_seconds=bar_seconds)
            elif (bar_seconds > 0 and len(key) == 42
                    and "v2" in str(entry.get("dex") or "").lower()):
                candles = onchain_bars(
                    key, str(entry.get("base_address") or ""),
                    bar_seconds=bar_seconds)
            else:
                candles = fetch_ohlcv_history(key, timeframe="hour",
                                              pages=pages)
            if key not in book.last_ts:
                book.last_ts[key] = candles[-1].ts
            else:
                update_pool(book, key, _symbol(entry.get("name", key)),
                            candles, lookback=20, trail_pct=15.0,
                            hard_stop_pct=10.0, fee_bps=50.0,
                            slippage_bps=50.0)
            book.save(paper_path)
            entry["paper_last_update"] = now()
            entry.pop("paper_error", None)
            updated.append(key)
        except Exception as exc:
            entry["paper_error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return updated


def retry_watch_candidates(registry: dict, cfg: TrailingConfig,
                           seen: set[str], limit: int = 5,
                           pages: int = 3, test_bars: int = 250,
                           step_bars: int = 250,
                           bar_seconds: int = 0) -> list[str]:
    """Retry walk-forward for safe watch candidates that dropped out of scans."""
    retried: list[str] = []
    for key, entry in registry["candidates"].items():
        if len(retried) >= limit:
            break
        if key in seen or entry.get("status") != "watch":
            continue
        if not entry.get("security_ok"):
            continue
        try:
            wf = walkforward_pool(key, cfg, test_bars=test_bars,
                                  step_bars=step_bars, timeframe="hour",
                                  pages=pages, bar_seconds=bar_seconds,
                                  base_address=str(entry.get("base_address") or ""),
                                  dex=str(entry.get("dex") or ""),
                                  quote_address=str(entry.get("quote_address") or ""))
        except Exception as exc:
            entry["validation"] = {
                "error": f"{type(exc).__name__}: {str(exc)[:120]}"}
            retried.append(key)
            continue
        entry["validation"] = asdict(wf)
        entry["status"] = "paper" if wf.passed else "rejected"
        retried.append(key)
    return retried


def run_once(duration: str, top: int = 10, pages: int = 2,
             registry_path: Path = DEFAULT_REGISTRY,
             paper_path: Path = DEFAULT_PAPER,
             source: str = "trending", bar_seconds: int = 0) -> dict:
    if source not in {"trending", "new", "both"}:
        raise ValueError("source must be trending, new or both")
    cfg = TrailingConfig(position_fraction=0.1, lookback=20, trail_pct=15.0,
                         hard_stop_pct=10.0, fee_bps=50.0,
                         slippage_bps=50.0, split=0.7)
    pools = []
    if source in {"trending", "both"}:
        pools.extend(screen_pools(
            fetch_trending_bsc(duration=duration),
            min_liquidity_usd=250_000,
            min_volume_h24=1_000_000,
            min_age_days=7.0))
    if source in {"new", "both"}:
        pools.extend(screen_new_pools(
            fetch_new_pools_bsc(pages=max(1, pages))))
    merged = {}
    for pool in pools:
        merged.setdefault(pool.address, pool)
    scans = scan_pools(list(merged.values()), cfg, top_n=top, pages=pages,
                       bar_seconds=bar_seconds)
    registry = load_registry(registry_path)
    book = PaperBook.load(paper_path)
    summary = {"duration": duration, "source": source,
               "scanned": len(scans), "paper": 0,
               "watch": 0, "rejected": 0, "errors": 0}
    for scan in scans:
        key = scan.pool.address
        status = "rejected"
        validation = {}
        if not scan.security_ok:
            status = "rejected"
        elif scan.passed:
            try:
                wf = walkforward_pool(key, cfg, test_bars=250, step_bars=250,
                                      timeframe="hour", pages=3,
                                      bar_seconds=bar_seconds,
                                      base_address=scan.pool.base_address,
                                      dex=scan.pool.dex,
                                      quote_address=scan.pool.quote_address)
                status = "paper" if wf.passed else "rejected"
                validation = asdict(wf)
            except Exception as exc:
                status = "watch"
                validation = {"error": f"{type(exc).__name__}: {str(exc)[:120]}"}
        else:
            status = "watch"
            validation = {}
        entry = registry["candidates"].get(key, {
            "pool": key, "name": scan.pool.name,
            "base_address": scan.pool.base_address, "first_seen": now(),
        })
        entry.update({
            "name": scan.pool.name,
            "dex": scan.pool.dex,
            "quote_address": scan.pool.quote_address,
            "last_seen": now(),
            "liquidity_usd": scan.pool.liquidity_usd,
            "volume_h24": scan.pool.volume_h24,
            "change_h6": scan.pool.change_h6,
            "security_ok": scan.security_ok,
            "security_reasons": scan.security_reasons,
            "metrics": scan.metrics,
            "status": status,
            "validation": validation,
        })
        registry["candidates"][key] = entry
        summary[status if status in summary else "watch"] += 1
        save_registry(registry_path, registry)
    summary["watch_retried"] = len(
        retry_watch_candidates(registry, cfg,
                               {scan.pool.address for scan in scans},
                               pages=max(1, pages + 1),
                               bar_seconds=bar_seconds))
    save_registry(registry_path, registry)
    summary["paper_updated"] = len(
        update_paper_book(registry, book, paper_path,
                          pages=max(1, pages + 1),
                          bar_seconds=bar_seconds))
    save_registry(registry_path, registry)
    summary["paper_trades"] = len(book.trades)
    summary["paper_equity"] = round(book.equity, 4)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=1)
    parser.add_argument("--interval", type=float, default=1800.0,
                        help="seconds between iterations")
    parser.add_argument("--durations", default="1h,6h,24h")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--pages", type=int, default=2)
    parser.add_argument("--source", default="trending",
                        choices=("trending", "new", "both"))
    parser.add_argument("--bar-seconds", type=int, default=0)
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--paper-state", default=str(DEFAULT_PAPER))
    args = parser.parse_args()
    durations = [item.strip() for item in args.durations.split(",")
                 if item.strip()]
    if not durations:
        raise SystemExit("no durations configured")
    index = 0
    while args.iterations < 0 or index < args.iterations:
        duration = durations[index % len(durations)]
        try:
            summary = run_once(duration, args.top, args.pages,
                               Path(args.registry), Path(args.paper_state),
                               source=args.source,
                               bar_seconds=args.bar_seconds)
            print(json.dumps({"iteration": index + 1, "at": now(), **summary}),
                  flush=True)
        except Exception as exc:
            print(json.dumps({"iteration": index + 1, "at": now(),
                              "error": f"{type(exc).__name__}: {str(exc)[:160]}"}),
                  flush=True)
        index += 1
        if args.iterations < 0 or index < args.iterations:
            time.sleep(max(0.0, args.interval))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
