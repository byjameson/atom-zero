"""Server-side read-only jobs for the web3 dashboard.

Runs from cron/systemd, writes JSON into the public dashboard data directory.
No wallet keys, signing or order submission.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

from .arbitrage import scan_v2_arbitrage
from .chains import (APESWAP_FACTORY, BAKERYSWAP_FACTORY, BISWAP_FACTORY,
                     BSC, BUSD_BSC, MDEX_FACTORY, USDT_BSC, WBNB)
from .costs import GasModel
from .evm import fetch_v2_pool
from .token_scan import scan_trending
from .trailing import TrailingConfig


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def arb_snapshot(data_dir: Path) -> dict:
    venues = [("pancake", BSC.factory, 25.0),
              ("biswap", BISWAP_FACTORY, 20.0),
              ("mdex", MDEX_FACTORY, 30.0),
              ("apeswap", APESWAP_FACTORY, 20.0),
              ("bakery", BAKERYSWAP_FACTORY, 30.0)]
    pools = {}
    errors = {}
    for name, factory, fee_bps in venues:
        try:
            pool, pair = fetch_v2_pool(
                BSC.rpc_url, factory, WBNB, USDT_BSC, "WBNB", "USDT",
                fee_bps, decimals0=18, decimals1=18)
            pools[name] = {"pool": pool, "pair": pair}
        except Exception as exc:
            errors[name] = f"{type(exc).__name__}: {str(exc)[:120]}"
    gas = GasModel(gas_units=150_000, base_fee_gwei=1.0,
                   priority_fee_gwei=0.0, native_usd=600.0)
    best = None
    best_label = None
    for left, right in combinations(sorted(pools), 2):
        candidate = scan_v2_arbitrage(
            pools[left]["pool"], pools[right]["pool"], "WBNB", 10.0,
            steps=100, gas=gas, token_in_usd=560.0,
            label_a=left, label_b=right)
        if candidate and (best is None
                          or candidate.net_profit_usd > best.net_profit_usd):
            best = candidate
            best_label = f"{left}/{right}"
    payload = {
        "ts": _now(),
        "chain": "bsc",
        "pools": {name: {
            "pair": info["pair"],
            "reserve0": info["pool"].reserve0,
            "reserve1": info["pool"].reserve1,
            "fee_bps": info["pool"].fee_bps,
        } for name, info in pools.items()},
        "errors": errors,
        "gas_usd": gas.gas_usd(),
        "best_pair": best_label,
        "best": asdict(best) if best else None,
    }
    _write(data_dir / "latest_arb.json", payload)
    with (data_dir / "arb_history.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload) + "\n")
    history = []
    for line in (data_dir / "arb_history.jsonl").read_text(
            encoding="utf-8").splitlines():
        if line.strip():
            try:
                history.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    nets = [(row.get("best") or {}).get("net_profit_usd") for row in history]
    nets = [value for value in nets if isinstance(value, (int, float))]
    _write(data_dir / "monitor_summary.json", {
        "ts": _now(),
        "snapshots": len(history),
        "profitable": sum(1 for value in nets if value > 0),
        "best_net_usd": max(nets) if nets else None,
        "latest_net_usd": nets[-1] if nets else None,
    })
    return payload


def trending_snapshot(data_dir: Path) -> dict:
    cfg = TrailingConfig(position_fraction=0.1, lookback=20, trail_pct=15.0,
                         hard_stop_pct=10.0, fee_bps=50.0,
                         slippage_bps=50.0, split=0.7)
    scans = scan_trending(top_n=10, cfg=cfg, pages=2, min_trades=3,
                          min_profit_factor=1.2, max_drawdown_pct=10.0)
    results = []
    for scan in scans:
        results.append({
            "name": scan.pool.name,
            "pool": scan.pool.address,
            "base_address": scan.pool.base_address,
            "liquidity_usd": scan.pool.liquidity_usd,
            "volume_h24": scan.pool.volume_h24,
            "change_h6": scan.pool.change_h6,
            "security_ok": scan.security_ok,
            "security_reasons": scan.security_reasons,
            "metrics": scan.metrics,
            "passed": scan.passed,
            "error": scan.error,
        })
    payload = {
        "ts": _now(),
        "scanned": len(results),
        "passed": sum(1 for item in results if item["passed"]),
        "results": results,
    }
    _write(data_dir / "trending.json", payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("arb", "trending", "both"))
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()
    data_dir = Path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    if args.command in ("arb", "both"):
        print(json.dumps(arb_snapshot(data_dir), indent=2))
    if args.command in ("trending", "both"):
        print(json.dumps(trending_snapshot(data_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
