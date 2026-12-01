"""Read-only DEX research CLI. No wallet, no signing, no live orders."""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

from .adaptive import run_adaptive
from .arbitrage import scan_v2_arbitrage
from .chains import (APESWAP_FACTORY, BAKERYSWAP_FACTORY, BSC,
                     BISWAP_FACTORY, BUSD_BSC, MDEX_FACTORY, USDT_BSC, WBNB)
from .costs import GasModel
from .evm import fetch_v2_pool, router_quote
from .newpools import fetch_new_pools_bsc, screen_new_pools
from .security import fetch_token_security, risk_reasons
from .ohlcv import fetch_ohlcv, fetch_ohlcv_history
from .paper_book import PaperBook, update_pool
from .solana import SOL_MINT, USDC_MINT, fetch_jupiter_quote
from .spread import spread_result
from .token_scan import (scan_pools, scan_trending, validate_pool,
                         walkforward_pool)
from .trades import (build_bars, collect_v2_swaps, fetch_v2_swaps,
                     read_swaps)
from .trailing import (TrailingConfig, run_trailing,
                       summarize_trailing)
from .trending import fetch_trending_bsc, screen_pools
from .triangular import PoolBook, scan_cycle
from .v2 import V2Pool, quote_v2
from .v3 import V3Pool, quote_v3


def cmd_quote_v2(args) -> int:
    pool = V2Pool(args.token0, args.token1, args.reserve0, args.reserve1,
                  fee_bps=args.fee_bps)
    quote = quote_v2(pool, args.token_in, args.amount_in)
    print(json.dumps(asdict(quote), indent=2))
    return 0


def cmd_quote_v3(args) -> int:
    pool = V3Pool(args.token0, args.token1, args.liquidity,
                  args.sqrt_price, fee_bps=args.fee_bps)
    quote = quote_v3(pool, args.token_in, args.amount_in)
    print(json.dumps(asdict(quote), indent=2))
    return 0


def cmd_fetch_pool(args) -> int:
    chain = BSC
    pool, pair = fetch_v2_pool(
        args.rpc or chain.rpc_url, chain.factory, args.token0, args.token1,
        args.symbol0, args.symbol1, args.fee_bps,
        decimals0=args.decimals0, decimals1=args.decimals1)
    result = {
        "chain": chain.name,
        "pair": pair,
        "token0": args.symbol0,
        "token1": args.symbol1,
        "reserve0": pool.reserve0,
        "reserve1": pool.reserve1,
        "fee_bps": pool.fee_bps,
    }
    if args.quote_in:
        quote = quote_v2(pool, args.quote_in, args.amount_in)
        result["quote"] = asdict(quote)
    print(json.dumps(result, indent=2))
    return 0


def _scan_bsc(args) -> dict:
    venues = [("pancake_v2", BSC.factory, 25.0),
              ("biswap_v2", BISWAP_FACTORY, 20.0),
              ("mdex_v2", MDEX_FACTORY, 30.0),
              ("apeswap_v2", APESWAP_FACTORY, 20.0),
              ("bakery_v2", BAKERYSWAP_FACTORY, 30.0)]
    rpc = args.rpc or BSC.rpc_url
    pools = {}
    errors = {}
    for name, factory, fee_bps in venues:
        try:
            pool, pair = fetch_v2_pool(
                rpc, factory, args.token0, args.token1,
                args.symbol0, args.symbol1, fee_bps,
                decimals0=args.decimals0, decimals1=args.decimals1)
            pools[name] = {"pool": pool, "pair": pair}
        except Exception as exc:  # read-only failure should not hide others
            errors[name] = f"{type(exc).__name__}: {str(exc)[:160]}"
    gas = GasModel(gas_units=args.gas_units,
                   base_fee_gwei=args.base_fee_gwei,
                   priority_fee_gwei=args.priority_fee_gwei,
                   native_usd=args.native_usd)
    best = None
    best_label = None
    names = sorted(pools)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            candidate = scan_v2_arbitrage(
                pools[left]["pool"], pools[right]["pool"], args.token_in,
                args.max_input, steps=args.steps, gas=gas,
                token_in_usd=args.token_in_usd,
                label_a=left, label_b=right)
            if candidate and (best is None
                              or candidate.net_profit_usd > best.net_profit_usd):
                best = candidate
                best_label = f"{left}/{right}"
    return {
        "chain": "bsc",
        "rpc": rpc,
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


def cmd_scan_bsc(args) -> int:
    print(json.dumps(_scan_bsc(args), indent=2))
    return 0


def cmd_monitor_bsc(args) -> int:
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        for i in range(args.iterations):
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            try:
                result = _scan_bsc(args)
            except Exception as exc:
                record = {"ts": stamp, "error": f"{type(exc).__name__}: {exc}"}
            else:
                record = {"ts": stamp, **result}
            handle.write(json.dumps(record) + "\n")
            handle.flush()
            best = record.get("best") or {}
            print(json.dumps({
                "iteration": i + 1,
                "ts": stamp,
                "best_pair": record.get("best_pair"),
                "net_profit_usd": best.get("net_profit_usd"),
                "profitable": bool(best.get("net_profit_usd", 0) > 0),
                "errors": record.get("errors"),
            }), flush=True)
            if i + 1 < args.iterations:
                time.sleep(args.interval)
    return 0


def cmd_quote_jupiter(args) -> int:
    quote = fetch_jupiter_quote(args.input_mint, args.output_mint,
                                args.amount, args.slippage_bps)
    print(json.dumps(asdict(quote), indent=2))
    return 0


def cmd_router_quote(args) -> int:
    tokens = {"WBNB": WBNB, "USDT": USDT_BSC, "BUSD": BUSD_BSC}
    symbols = [part.strip().upper() for part in args.path.split(",") if part.strip()]
    if len(symbols) < 2 or any(symbol not in tokens for symbol in symbols):
        raise SystemExit("path must be at least two of WBNB/USDT/BUSD")
    raw = int(args.amount_in * 10 ** args.decimals)
    amounts = router_quote(args.rpc or BSC.rpc_url, BSC.router, raw,
                           [tokens[symbol] for symbol in symbols])
    print(json.dumps({
        "path": symbols,
        "amounts_raw": amounts,
        "amounts_human": [round(value / 10 ** args.decimals, 8)
                          for value in amounts],
    }, indent=2))
    return 0


def cmd_security(args) -> int:
    token = fetch_token_security(args.address, chain_id=args.chain_id)
    print(json.dumps({"security": asdict(token),
                      "risk_reasons": risk_reasons(token)}, indent=2))
    return 0


def cmd_scan_triangle_bsc(args) -> int:
    rpc = args.rpc or BSC.rpc_url
    pools = []
    pairs = {}
    for token0, token1, symbol0, symbol1 in (
            (WBNB, USDT_BSC, "WBNB", "USDT"),
            (USDT_BSC, BUSD_BSC, "USDT", "BUSD"),
            (BUSD_BSC, WBNB, "BUSD", "WBNB")):
        pool, pair = fetch_v2_pool(
            rpc, BSC.factory, token0, token1, symbol0, symbol1,
            args.fee_bps, decimals0=18, decimals1=18)
        pools.append(pool)
        pairs[f"{symbol0}/{symbol1}"] = pair
    book = PoolBook(pools)
    gas = GasModel(gas_units=args.gas_units,
                   base_fee_gwei=args.base_fee_gwei,
                   priority_fee_gwei=args.priority_fee_gwei,
                   native_usd=args.native_usd)
    cycles = [["WBNB", "USDT", "BUSD", "WBNB"],
              ["WBNB", "BUSD", "USDT", "WBNB"]]
    best = None
    for path in cycles:
        candidate = scan_cycle(book, path, args.max_input, steps=args.steps,
                               gas=gas, token_in_usd=args.token_in_usd)
        if candidate and (best is None
                          or candidate.net_profit_usd > best.net_profit_usd):
            best = candidate
    print(json.dumps({
        "chain": "bsc",
        "pairs": pairs,
        "gas_usd": gas.gas_usd(),
        "best": asdict(best) if best else None,
    }, indent=2))
    return 0


def cmd_scan_triangle_multi_bsc(args) -> int:
    rpc = args.rpc or BSC.rpc_url
    venues = [("pancake", BSC.factory, 25.0),
              ("biswap", BISWAP_FACTORY, 20.0),
              ("mdex", MDEX_FACTORY, 30.0)]
    pairs = [
        (WBNB, USDT_BSC, "WBNB", "USDT"),
        (USDT_BSC, BUSD_BSC, "USDT", "BUSD"),
        (BUSD_BSC, WBNB, "BUSD", "WBNB"),
    ]
    pool_sets = []
    errors = {}
    for token0, token1, symbol0, symbol1 in pairs:
        found = []
        for venue, factory, fee_bps in venues:
            try:
                pool, _pair = fetch_v2_pool(
                    rpc, factory, token0, token1, symbol0, symbol1,
                    fee_bps, decimals0=18, decimals1=18)
                found.append((venue, pool))
            except Exception as exc:
                errors[f"{venue}:{symbol0}/{symbol1}"] = (
                    f"{type(exc).__name__}: {str(exc)[:100]}")
        pool_sets.append(found)
    gas = GasModel(gas_units=args.gas_units,
                   base_fee_gwei=args.base_fee_gwei,
                   priority_fee_gwei=args.priority_fee_gwei,
                   native_usd=args.native_usd)
    best = None
    best_label = None
    for combo in product(*pool_sets):
        if any(not item for item in combo):
            continue
        labels = [item[0] for item in combo]
        book = PoolBook([item[1] for item in combo])
        for path in (["WBNB", "USDT", "BUSD", "WBNB"],
                     ["WBNB", "BUSD", "USDT", "WBNB"]):
            candidate = scan_cycle(book, path, args.max_input,
                                   steps=args.steps, gas=gas,
                                   token_in_usd=args.token_in_usd)
            if candidate and (best is None
                              or candidate.net_profit_usd > best.net_profit_usd):
                best = candidate
                best_label = labels
    print(json.dumps({
        "chain": "bsc",
        "venues": [venue for venue, _f, _b in venues],
        "errors": errors,
        "gas_usd": gas.gas_usd(),
        "best_venues": best_label,
        "best": asdict(best) if best else None,
    }, indent=2))
    return 0


def cmd_trending_bsc(args) -> int:
    raw = fetch_trending_bsc()
    pools = screen_pools(
        raw,
        min_liquidity_usd=args.min_liquidity,
        min_volume_h24=args.min_volume,
        min_age_days=args.min_age_days,
        max_abs_change_h6=args.max_change)
    pools = pools[:args.limit]
    output = []
    for pool in pools:
        item = {
            "name": pool.name,
            "pool": pool.address,
            "dex": pool.dex,
            "base_address": pool.base_address,
            "price_usd": pool.price_usd,
            "liquidity_usd": pool.liquidity_usd,
            "volume_h24": pool.volume_h24,
            "change_h1": pool.change_h1,
            "change_h6": pool.change_h6,
            "change_h24": pool.change_h24,
            "age_days": pool.age_days,
            "buys_h24": pool.buys_h24,
            "sells_h24": pool.sells_h24,
        }
        if args.security and pool.base_address.startswith("0x"):
            try:
                token = fetch_token_security(pool.base_address, chain_id=56)
                item["security"] = asdict(token)
                item["risk_reasons"] = risk_reasons(token)
            except Exception as exc:
                item["security_error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
        if not args.safe_only or not item.get("risk_reasons"):
            output.append(item)
    print(json.dumps({
        "network": "bsc",
        "scanned": len(raw),
        "selected": len(output),
        "pools": output,
    }, indent=2))
    return 0


def add_strategy_args(parser) -> None:
    parser.add_argument("--entry-mode", default="breakout",
                        choices=("breakout", "momentum", "mean_reversion"))
    parser.add_argument("--volume-mult", type=float, default=0.0)
    parser.add_argument("--dip-pct", type=float, default=5.0)


def cmd_backtest_trailing(args) -> int:
    candles = fetch_ohlcv(args.pool, timeframe=args.timeframe,
                          limit=args.limit, network=args.network)
    result = run_trailing(candles, TrailingConfig(
        initial_equity=args.equity,
        position_fraction=args.position_fraction,
        lookback=args.lookback,
        trail_pct=args.trail_pct,
        hard_stop_pct=args.hard_stop,
        max_hold_bars=args.max_hold,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        split=args.split,
        entry_mode=args.entry_mode,
        volume_mult=args.volume_mult,
        dip_pct=args.dip_pct))
    print(json.dumps({
        "network": args.network,
        "pool": args.pool,
        "timeframe": args.timeframe,
        "candles": len(candles),
        "test_start_fraction": args.split,
        "metrics": summarize_trailing(result),
        "trades": [asdict(trade) for trade in result.trades],
    }, indent=2))
    return 0


def _scan_rows(scans) -> list[dict]:
    return [{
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
    } for scan in scans]


def cmd_scan_trending_trailing(args) -> int:
    cfg = TrailingConfig(
        initial_equity=args.equity,
        position_fraction=args.position_fraction,
        lookback=args.lookback,
        trail_pct=args.trail_pct,
        hard_stop_pct=args.hard_stop,
        max_hold_bars=args.max_hold,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        split=args.split,
        entry_mode=args.entry_mode,
        volume_mult=args.volume_mult,
        dip_pct=args.dip_pct)
    scans = scan_trending(
        top_n=args.top,
        min_liquidity_usd=args.min_liquidity,
        min_volume_h24=args.min_volume,
        min_age_days=args.min_age_days,
        cfg=cfg, timeframe=args.timeframe, limit=args.limit,
        min_trades=args.min_trades,
        min_profit_factor=args.min_profit_factor,
        max_drawdown_pct=args.max_drawdown, pages=args.pages,
        duration=args.duration, bar_seconds=args.bar_seconds)
    output = [row for row, scan in zip(_scan_rows(scans), scans)
              if not args.pass_only or scan.passed]
    print(json.dumps({
        "scanned": len(scans),
        "passed": sum(1 for scan in scans if scan.passed),
        "results": output,
    }, indent=2))
    return 0


def cmd_new_pools(args) -> int:
    pools = fetch_new_pools_bsc(pages=args.pages)
    if args.screen:
        pools = screen_new_pools(
            pools, min_liquidity_usd=args.min_liquidity,
            min_volume_h24=args.min_volume,
            max_age_days=args.max_age_days)
    rows = [asdict(pool) for pool in pools[:args.limit]]
    print(json.dumps({"fetched": len(pools), "pools": rows}, indent=2))
    return 0


def cmd_scan_new_pools_trailing(args) -> int:
    cfg = TrailingConfig(
        initial_equity=args.equity,
        position_fraction=args.position_fraction,
        lookback=args.lookback,
        trail_pct=args.trail_pct,
        hard_stop_pct=args.hard_stop,
        max_hold_bars=args.max_hold,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        split=args.split,
        entry_mode=args.entry_mode,
        volume_mult=args.volume_mult,
        dip_pct=args.dip_pct)
    pools = screen_new_pools(
        fetch_new_pools_bsc(pages=args.new_pages),
        min_liquidity_usd=args.min_liquidity,
        min_volume_h24=args.min_volume,
        max_age_days=args.max_age_days)
    scans = scan_pools(
        pools, cfg, top_n=args.top, timeframe=args.timeframe,
        limit=args.limit, min_trades=args.min_trades,
        min_profit_factor=args.min_profit_factor,
        max_drawdown_pct=args.max_drawdown, pages=args.pages,
        bar_seconds=args.bar_seconds)
    output = [row for row, scan in zip(_scan_rows(scans), scans)
              if not args.pass_only or scan.passed]
    print(json.dumps({
        "scanned": len(scans),
        "passed": sum(1 for scan in scans if scan.passed),
        "results": output,
    }, indent=2))
    return 0


def cmd_validate_trailing(args) -> int:
    cfg = TrailingConfig(
        initial_equity=args.equity,
        position_fraction=args.position_fraction,
        lookback=args.lookback,
        trail_pct=args.trail_pct,
        hard_stop_pct=args.hard_stop,
        max_hold_bars=args.max_hold,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        split=0.7,
        entry_mode=args.entry_mode,
        volume_mult=args.volume_mult,
        dip_pct=args.dip_pct)
    splits = tuple(float(part) for part in args.splits.split(",") if part.strip())
    result = validate_pool(args.pool, cfg, splits=splits,
                           timeframe=args.timeframe, limit=args.limit,
                           pages=args.pages,
                           bar_seconds=args.bar_seconds,
                           base_address=args.base_address,
                           dex=args.dex,
                           quote_address=args.quote_address)
    print(json.dumps(asdict(result), indent=2))
    return 0 if result.passed else 2


def cmd_walkforward_trailing(args) -> int:
    cfg = TrailingConfig(
        initial_equity=args.equity,
        position_fraction=args.position_fraction,
        lookback=args.lookback,
        trail_pct=args.trail_pct,
        hard_stop_pct=args.hard_stop,
        max_hold_bars=args.max_hold,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
        split=0.1,
        entry_mode=args.entry_mode,
        volume_mult=args.volume_mult,
        dip_pct=args.dip_pct)
    result = walkforward_pool(args.pool, cfg, test_bars=args.test_bars,
                              step_bars=args.step_bars,
                              timeframe=args.timeframe, limit=args.limit,
                              pages=args.pages,
                              bar_seconds=args.bar_seconds,
                              base_address=args.base_address,
                              dex=args.dex,
                              quote_address=args.quote_address)
    print(json.dumps(asdict(result), indent=2))
    return 0 if result.passed else 2


def _read_swaps(path: str) -> list:
    return read_swaps(path)


def cmd_collect_trades(args) -> int:
    return collect_v2_swaps(
        args.pool, args.out, args.state,
        token0_decimals=args.token0_decimals,
        token1_decimals=args.token1_decimals,
        iterations=args.iterations, interval_s=args.interval,
        max_span=args.max_span)


def cmd_trade_bars(args) -> int:
    swaps = _read_swaps(args.input)
    bars = build_bars(swaps, interval_s=args.interval,
                      start_ts=args.start_ts or None,
                      end_ts=args.end_ts or None,
                      invert=args.invert)
    payload = {
        "swaps": len(swaps),
        "bars": len(bars),
        "interval_s": args.interval,
        "start": bars[0].ts if bars else None,
        "end": bars[-1].ts if bars else None,
        "last_close": bars[-1].close if bars else None,
    }
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="\n") as handle:
            for bar in bars:
                handle.write(json.dumps(asdict(bar), sort_keys=True) + "\n")
        payload["out"] = str(target)
    if args.json:
        payload["candles"] = [asdict(bar) for bar in bars]
    print(json.dumps(payload, indent=2))
    return 0


def cmd_trade_backtest(args) -> int:
    swaps = _read_swaps(args.input)
    bars = build_bars(swaps, interval_s=args.interval,
                      start_ts=args.start_ts or None,
                      end_ts=args.end_ts or None,
                      invert=args.invert)
    cfg = TrailingConfig(
        initial_equity=args.equity,
        position_fraction=args.position_fraction,
        lookback=args.lookback, trail_pct=args.trail_pct,
        hard_stop_pct=args.hard_stop, max_hold_bars=args.max_hold,
        fee_bps=args.fee_bps, slippage_bps=args.slippage_bps,
        split=args.split, entry_mode=args.entry_mode,
        volume_mult=args.volume_mult, dip_pct=args.dip_pct)
    result = run_trailing(bars, cfg)
    print(json.dumps({
        "swaps": len(swaps), "bars": len(bars),
        "interval_s": args.interval,
        "metrics": summarize_trailing(result),
        "trades": [asdict(trade) for trade in result.trades],
    }, indent=2))
    return 0


def cmd_cross_venue_spread(args) -> int:
    a = build_bars(read_swaps(args.a), interval_s=args.interval)
    b = build_bars(read_swaps(args.b), interval_s=args.interval)
    result = spread_result(
        a, b, fee_a_bps=args.fee_a_bps, fee_b_bps=args.fee_b_bps,
        slippage_bps=args.slippage_bps)
    print(json.dumps(asdict(result), indent=2))
    return 0 if result.passed else 2


def cmd_adaptive_trades(args) -> int:
    swaps = _read_swaps(args.input)
    bars = build_bars(swaps, interval_s=args.interval,
                      start_ts=args.start_ts or None,
                      end_ts=args.end_ts or None)
    result = run_adaptive(
        args.pool or args.input, bars,
        train_bars=args.train_bars, test_bars=args.test_bars,
        step_bars=args.step_bars, fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps)
    print(json.dumps(asdict(result), indent=2))
    return 0 if result.passed else 2


def cmd_research_loop(args) -> int:
    from .loop import run_once
    payload = run_once(args.duration, top=args.top, pages=args.pages,
                       registry_path=Path(args.registry),
                       paper_path=Path(args.paper_state),
                       source=args.source,
                       bar_seconds=args.bar_seconds)
    print(json.dumps(payload, indent=2))
    return 0


def cmd_report(args) -> int:
    from .report import write_report
    path = write_report(args.registry, args.paper_state, args.out)
    print(json.dumps({"report": str(path)}, indent=2))
    return 0


def cmd_paper_monitor(args) -> int:
    from .loop import load_registry, save_registry, update_paper_book
    from .portfolio import apply_allocations, select_allocations
    registry_path = Path(args.registry)
    paper_path = Path(args.paper_state)
    registry = load_registry(registry_path)
    book = PaperBook.load(paper_path)
    allocations = []
    if args.allocate:
        allocations = select_allocations(
            registry, max_positions=args.max_positions,
            per_position=args.per_position, max_gross=args.max_gross)
        apply_allocations(book, allocations)
        book.save(paper_path)
    updated = update_paper_book(registry, book, paper_path, pages=args.pages,
                                bar_seconds=args.bar_seconds)
    save_registry(registry_path, registry)
    print(json.dumps({
        "registry": str(registry_path),
        "updated": len(updated),
        "pools": updated,
        "allocations": [asdict(item) for item in allocations],
        "equity": round(book.equity, 6),
        "open_positions": len(book.positions),
        "trades": len(book.trades),
    }, indent=2))
    return 0


def cmd_paper_update(args) -> int:
    book = PaperBook.load(args.state)
    if args.position_fraction:
        book.position_fraction = args.position_fraction
    candles = (fetch_ohlcv(args.pool, timeframe=args.timeframe,
                           limit=args.limit)
               if args.pages <= 1 else
               fetch_ohlcv_history(args.pool, timeframe=args.timeframe,
                                   pages=args.pages, limit=args.limit))
    if args.start_forward:
        book.last_ts[args.pool] = candles[-1].ts
        book.save(args.state)
        print(json.dumps({
            "state": args.state,
            "started_forward": args.pool,
            "last_ts": candles[-1].ts,
            "equity": round(book.equity, 6),
        }, indent=2))
        return 0
    update_pool(book, args.pool, args.symbol, candles,
                lookback=args.lookback, trail_pct=args.trail_pct,
                hard_stop_pct=args.hard_stop, fee_bps=args.fee_bps,
                slippage_bps=args.slippage_bps)
    book.save(args.state)
    print(json.dumps({
        "state": args.state,
        "equity": round(book.equity, 6),
        "position": book.positions.get(args.pool),
        "trades": len(book.trades),
        "last_ts": book.last_ts.get(args.pool),
    }, indent=2))
    return 0


def cmd_arb_v2(args) -> int:
    a = V2Pool(args.token0, args.token1, args.a0, args.a1,
               fee_bps=args.fee_a_bps)
    b = V2Pool(args.token0, args.token1, args.b0, args.b1,
               fee_bps=args.fee_b_bps)
    gas = GasModel(gas_units=args.gas_units,
                   base_fee_gwei=args.base_fee_gwei,
                   priority_fee_gwei=args.priority_fee_gwei,
                   native_usd=args.native_usd)
    best = scan_v2_arbitrage(a, b, args.token_in, args.max_input,
                             steps=args.steps, gas=gas,
                             token_in_usd=args.token_in_usd)
    print(json.dumps(asdict(best) if best else None, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    q2 = sub.add_parser("quote-v2", help="Uniswap-v2 exact-input quote")
    q2.add_argument("--token0", required=True)
    q2.add_argument("--token1", required=True)
    q2.add_argument("--reserve0", type=float, required=True)
    q2.add_argument("--reserve1", type=float, required=True)
    q2.add_argument("--fee-bps", type=float, default=30.0)
    q2.add_argument("--token-in", required=True)
    q2.add_argument("--amount-in", type=float, required=True)
    q2.set_defaults(func=cmd_quote_v2)

    q3 = sub.add_parser("quote-v3", help="single-range Uniswap-v3 quote")
    q3.add_argument("--token0", required=True)
    q3.add_argument("--token1", required=True)
    q3.add_argument("--liquidity", type=float, required=True)
    q3.add_argument("--sqrt-price", type=float, required=True)
    q3.add_argument("--fee-bps", type=float, default=500.0)
    q3.add_argument("--token-in", required=True)
    q3.add_argument("--amount-in", type=float, required=True)
    q3.set_defaults(func=cmd_quote_v3)

    fetch = sub.add_parser("fetch-pool", help="read a BSC v2 pool via RPC")
    fetch.add_argument("--token0", default=WBNB)
    fetch.add_argument("--token1", default=USDT_BSC)
    fetch.add_argument("--symbol0", default="WBNB")
    fetch.add_argument("--symbol1", default="USDT")
    fetch.add_argument("--fee-bps", type=float, default=25.0)
    fetch.add_argument("--decimals0", type=int, default=18)
    fetch.add_argument("--decimals1", type=int, default=18)
    fetch.add_argument("--rpc", default="")
    fetch.add_argument("--quote-in", default="")
    fetch.add_argument("--amount-in", type=float, default=0.0)
    fetch.set_defaults(func=cmd_fetch_pool)

    jup = sub.add_parser("quote-jupiter", help="read-only Solana Jupiter quote")
    jup.add_argument("--input-mint", default=SOL_MINT)
    jup.add_argument("--output-mint", default=USDC_MINT)
    jup.add_argument("--amount", type=int, required=True,
                     help="raw integer amount, e.g. 1000000000 = 1 SOL")
    jup.add_argument("--slippage-bps", type=int, default=50)
    jup.set_defaults(func=cmd_quote_jupiter)

    sec = sub.add_parser("security", help="read-only GoPlus token safety")
    sec.add_argument("--address", required=True)
    sec.add_argument("--chain-id", type=int, default=56)
    sec.set_defaults(func=cmd_security)

    trend = sub.add_parser("trending-bsc",
                           help="read-only BSC trending-pool screener")
    trend.add_argument("--min-liquidity", type=float, default=250_000.0)
    trend.add_argument("--min-volume", type=float, default=1_000_000.0)
    trend.add_argument("--min-age-days", type=float, default=7.0)
    trend.add_argument("--max-change", type=float, default=200.0)
    trend.add_argument("--limit", type=int, default=10)
    trend.add_argument("--security", action="store_true")
    trend.add_argument("--safe-only", action="store_true")
    trend.set_defaults(func=cmd_trending_bsc)

    trail = sub.add_parser("backtest-trailing",
                           help="read-only trailing-stop token backtest")
    trail.add_argument("--pool", required=True)
    trail.add_argument("--network", default="bsc")
    trail.add_argument("--timeframe", default="hour")
    trail.add_argument("--limit", type=int, default=1000)
    trail.add_argument("--equity", type=float, default=10_000.0)
    trail.add_argument("--position-fraction", type=float, default=0.1)
    trail.add_argument("--lookback", type=int, default=20)
    trail.add_argument("--trail-pct", type=float, default=15.0)
    trail.add_argument("--hard-stop", type=float, default=10.0)
    trail.add_argument("--max-hold", type=int, default=0)
    trail.add_argument("--fee-bps", type=float, default=50.0)
    trail.add_argument("--slippage-bps", type=float, default=50.0)
    trail.add_argument("--split", type=float, default=0.7)
    add_strategy_args(trail)
    trail.set_defaults(func=cmd_backtest_trailing)

    scan_t = sub.add_parser("scan-trending-trailing",
                            help="screen safe trending BSC tokens with a trailing backtest")
    scan_t.add_argument("--top", type=int, default=10)
    scan_t.add_argument("--duration", default="24h",
                        choices=("1h", "6h", "24h"))
    scan_t.add_argument("--min-liquidity", type=float, default=250_000.0)
    scan_t.add_argument("--min-volume", type=float, default=1_000_000.0)
    scan_t.add_argument("--min-age-days", type=float, default=7.0)
    scan_t.add_argument("--timeframe", default="hour")
    scan_t.add_argument("--limit", type=int, default=1000)
    scan_t.add_argument("--pages", type=int, default=1)
    scan_t.add_argument("--equity", type=float, default=10_000.0)
    scan_t.add_argument("--position-fraction", type=float, default=0.1)
    scan_t.add_argument("--lookback", type=int, default=20)
    scan_t.add_argument("--trail-pct", type=float, default=15.0)
    scan_t.add_argument("--hard-stop", type=float, default=10.0)
    scan_t.add_argument("--max-hold", type=int, default=0)
    scan_t.add_argument("--fee-bps", type=float, default=50.0)
    scan_t.add_argument("--slippage-bps", type=float, default=50.0)
    scan_t.add_argument("--split", type=float, default=0.7)
    scan_t.add_argument("--min-trades", type=int, default=3)
    scan_t.add_argument("--min-profit-factor", type=float, default=1.2)
    scan_t.add_argument("--max-drawdown", type=float, default=10.0)
    scan_t.add_argument("--pass-only", action="store_true")
    scan_t.add_argument("--bar-seconds", type=int, default=0)
    add_strategy_args(scan_t)
    scan_t.set_defaults(func=cmd_scan_trending_trailing)

    np = sub.add_parser("new-pools-bsc",
                        help="read-only BSC new-pool discovery")
    np.add_argument("--pages", type=int, default=1)
    np.add_argument("--screen", action="store_true")
    np.add_argument("--min-liquidity", type=float, default=1_000.0)
    np.add_argument("--min-volume", type=float, default=2_500.0)
    np.add_argument("--max-age-days", type=float, default=2.0)
    np.add_argument("--limit", type=int, default=20)
    np.set_defaults(func=cmd_new_pools)

    npt = sub.add_parser("scan-new-pools-trailing",
                         help="screen new BSC pools with a trailing backtest")
    npt.add_argument("--new-pages", type=int, default=1)
    npt.add_argument("--top", type=int, default=10)
    npt.add_argument("--min-liquidity", type=float, default=1_000.0)
    npt.add_argument("--min-volume", type=float, default=2_500.0)
    npt.add_argument("--max-age-days", type=float, default=2.0)
    npt.add_argument("--timeframe", default="hour")
    npt.add_argument("--limit", type=int, default=1000)
    npt.add_argument("--pages", type=int, default=1)
    npt.add_argument("--equity", type=float, default=10_000.0)
    npt.add_argument("--position-fraction", type=float, default=0.1)
    npt.add_argument("--lookback", type=int, default=20)
    npt.add_argument("--trail-pct", type=float, default=15.0)
    npt.add_argument("--hard-stop", type=float, default=10.0)
    npt.add_argument("--max-hold", type=int, default=0)
    npt.add_argument("--fee-bps", type=float, default=50.0)
    npt.add_argument("--slippage-bps", type=float, default=50.0)
    npt.add_argument("--split", type=float, default=0.7)
    npt.add_argument("--min-trades", type=int, default=3)
    npt.add_argument("--min-profit-factor", type=float, default=1.2)
    npt.add_argument("--max-drawdown", type=float, default=10.0)
    npt.add_argument("--pass-only", action="store_true")
    npt.add_argument("--bar-seconds", type=int, default=0)
    add_strategy_args(npt)
    npt.set_defaults(func=cmd_scan_new_pools_trailing)

    val = sub.add_parser("validate-trailing",
                         help="multi-split validation of a trailing candidate")
    val.add_argument("--pool", required=True)
    val.add_argument("--timeframe", default="hour")
    val.add_argument("--limit", type=int, default=1000)
    val.add_argument("--pages", type=int, default=3)
    val.add_argument("--splits", default="0.5,0.6,0.7,0.8")
    val.add_argument("--equity", type=float, default=10_000.0)
    val.add_argument("--position-fraction", type=float, default=0.1)
    val.add_argument("--lookback", type=int, default=20)
    val.add_argument("--trail-pct", type=float, default=15.0)
    val.add_argument("--hard-stop", type=float, default=10.0)
    val.add_argument("--max-hold", type=int, default=0)
    val.add_argument("--fee-bps", type=float, default=50.0)
    val.add_argument("--slippage-bps", type=float, default=50.0)
    val.add_argument("--bar-seconds", type=int, default=0)
    val.add_argument("--base-address", default="")
    val.add_argument("--dex", default="")
    val.add_argument("--quote-address", default="")
    add_strategy_args(val)
    val.set_defaults(func=cmd_validate_trailing)

    wf_t = sub.add_parser("walkforward-trailing",
                          help="non-overlapping walk-forward trailing test")
    wf_t.add_argument("--pool", required=True)
    wf_t.add_argument("--timeframe", default="hour")
    wf_t.add_argument("--limit", type=int, default=1000)
    wf_t.add_argument("--pages", type=int, default=3)
    wf_t.add_argument("--test-bars", type=int, default=250)
    wf_t.add_argument("--step-bars", type=int, default=250)
    wf_t.add_argument("--equity", type=float, default=10_000.0)
    wf_t.add_argument("--position-fraction", type=float, default=0.1)
    wf_t.add_argument("--lookback", type=int, default=20)
    wf_t.add_argument("--trail-pct", type=float, default=15.0)
    wf_t.add_argument("--hard-stop", type=float, default=10.0)
    wf_t.add_argument("--max-hold", type=int, default=0)
    wf_t.add_argument("--fee-bps", type=float, default=50.0)
    wf_t.add_argument("--slippage-bps", type=float, default=50.0)
    wf_t.add_argument("--bar-seconds", type=int, default=0)
    wf_t.add_argument("--base-address", default="")
    wf_t.add_argument("--dex", default="")
    wf_t.add_argument("--quote-address", default="")
    add_strategy_args(wf_t)
    wf_t.set_defaults(func=cmd_walkforward_trailing)

    paper = sub.add_parser("paper-update",
                           help="update a persistent paper trailing book")
    paper.add_argument("--state", required=True)
    paper.add_argument("--pool", required=True)
    paper.add_argument("--symbol", required=True)
    paper.add_argument("--timeframe", default="hour")
    paper.add_argument("--limit", type=int, default=1000)
    paper.add_argument("--pages", type=int, default=3)
    paper.add_argument("--lookback", type=int, default=20)
    paper.add_argument("--trail-pct", type=float, default=15.0)
    paper.add_argument("--hard-stop", type=float, default=10.0)
    paper.add_argument("--fee-bps", type=float, default=50.0)
    paper.add_argument("--slippage-bps", type=float, default=50.0)
    paper.add_argument("--position-fraction", type=float, default=0.1)
    paper.add_argument("--start-forward", action="store_true")
    paper.set_defaults(func=cmd_paper_update)

    ct = sub.add_parser("collect-trades",
                        help="collect BSC V2 Swap events for sub-minute bars")
    ct.add_argument("--pool", required=True)
    ct.add_argument("--out", default="data/trades/swaps.jsonl")
    ct.add_argument("--state", default="data/trades/state.json")
    ct.add_argument("--token0-decimals", type=int, default=18)
    ct.add_argument("--token1-decimals", type=int, default=18)
    ct.add_argument("--iterations", type=int, default=1)
    ct.add_argument("--interval", type=float, default=10.0)
    ct.add_argument("--max-span", type=int, default=1000)
    ct.set_defaults(func=cmd_collect_trades)

    tb = sub.add_parser("trade-bars",
                        help="aggregate collected swaps into fixed-width bars")
    tb.add_argument("--input", required=True)
    tb.add_argument("--interval", type=int, default=10)
    tb.add_argument("--start-ts", type=int, default=0)
    tb.add_argument("--end-ts", type=int, default=0)
    tb.add_argument("--out", default="")
    tb.add_argument("--json", action="store_true")
    tb.add_argument("--invert", action="store_true")
    tb.set_defaults(func=cmd_trade_bars)

    tbt = sub.add_parser("trade-backtest",
                         help="trailing backtest on collected 10s bars")
    tbt.add_argument("--input", required=True)
    tbt.add_argument("--interval", type=int, default=10)
    tbt.add_argument("--start-ts", type=int, default=0)
    tbt.add_argument("--end-ts", type=int, default=0)
    tbt.add_argument("--equity", type=float, default=10_000.0)
    tbt.add_argument("--position-fraction", type=float, default=0.1)
    tbt.add_argument("--lookback", type=int, default=20)
    tbt.add_argument("--trail-pct", type=float, default=2.0)
    tbt.add_argument("--hard-stop", type=float, default=1.0)
    tbt.add_argument("--max-hold", type=int, default=0)
    tbt.add_argument("--fee-bps", type=float, default=50.0)
    tbt.add_argument("--slippage-bps", type=float, default=50.0)
    tbt.add_argument("--split", type=float, default=0.7)
    tbt.add_argument("--invert", action="store_true")
    add_strategy_args(tbt)
    tbt.set_defaults(func=cmd_trade_backtest)

    at = sub.add_parser("adaptive-trades",
                        help="out-of-sample adaptive walk-forward on collected swaps")
    at.add_argument("--input", required=True)
    at.add_argument("--pool", default="")
    at.add_argument("--interval", type=int, default=10)
    at.add_argument("--train-bars", type=int, default=60)
    at.add_argument("--test-bars", type=int, default=30)
    at.add_argument("--step-bars", type=int, default=30)
    at.add_argument("--fee-bps", type=float, default=10.0)
    at.add_argument("--slippage-bps", type=float, default=10.0)
    at.add_argument("--start-ts", type=int, default=0)
    at.add_argument("--end-ts", type=int, default=0)
    at.set_defaults(func=cmd_adaptive_trades)

    sp = sub.add_parser("cross-venue-spread",
                        help="same-token spread between two collected pools")
    sp.add_argument("--a", required=True)
    sp.add_argument("--b", required=True)
    sp.add_argument("--interval", type=int, default=10)
    sp.add_argument("--fee-a-bps", type=float, default=10.0)
    sp.add_argument("--fee-b-bps", type=float, default=10.0)
    sp.add_argument("--slippage-bps", type=float, default=10.0)
    sp.set_defaults(func=cmd_cross_venue_spread)

    loop_p = sub.add_parser("research-loop",
                            help="scan, validate and register paper candidates")
    loop_p.add_argument("--duration", default="24h",
                        choices=("1h", "6h", "24h"))
    loop_p.add_argument("--source", default="trending",
                        choices=("trending", "new", "both"))
    loop_p.add_argument("--bar-seconds", type=int, default=0)
    loop_p.add_argument("--top", type=int, default=10)
    loop_p.add_argument("--pages", type=int, default=2)
    loop_p.add_argument("--registry", default="research/registry.json")
    loop_p.add_argument("--paper-state", default="data/paper_forward.json")
    loop_p.set_defaults(func=cmd_research_loop)

    monitor_p = sub.add_parser("paper-monitor",
                               help="update paper candidates from the registry only")
    monitor_p.add_argument("--registry", default="research/registry.json")
    monitor_p.add_argument("--paper-state", default="data/paper_forward.json")
    monitor_p.add_argument("--pages", type=int, default=3)
    monitor_p.add_argument("--bar-seconds", type=int, default=0)
    monitor_p.add_argument("--allocate", action="store_true")
    monitor_p.add_argument("--max-positions", type=int, default=3)
    monitor_p.add_argument("--per-position", type=float, default=0.2)
    monitor_p.add_argument("--max-gross", type=float, default=0.6)
    monitor_p.set_defaults(func=cmd_paper_monitor)

    report_p = sub.add_parser("report-web3",
                              help="render the registry and paper book as Markdown")
    report_p.add_argument("--registry", default="research/registry.json")
    report_p.add_argument("--paper-state", default="data/paper_forward.json")
    report_p.add_argument("--out", default="research/REPORT.md")
    report_p.set_defaults(func=cmd_report)

    rq = sub.add_parser("router-quote", help="read-only Pancake router quote")
    rq.add_argument("--path", default="WBNB,USDT")
    rq.add_argument("--amount-in", type=float, required=True)
    rq.add_argument("--decimals", type=int, default=18)
    rq.add_argument("--rpc", default="")
    rq.set_defaults(func=cmd_router_quote)

    scan = sub.add_parser("scan-bsc", help="read-only Pancake/BiSwap arb scan")
    scan.add_argument("--token0", default=WBNB)
    scan.add_argument("--token1", default=USDT_BSC)
    scan.add_argument("--symbol0", default="WBNB")
    scan.add_argument("--symbol1", default="USDT")
    scan.add_argument("--decimals0", type=int, default=18)
    scan.add_argument("--decimals1", type=int, default=18)
    scan.add_argument("--token-in", default="WBNB")
    scan.add_argument("--max-input", type=float, default=10.0)
    scan.add_argument("--steps", type=int, default=200)
    scan.add_argument("--token-in-usd", type=float, default=560.0)
    scan.add_argument("--rpc", default="")
    scan.add_argument("--gas-units", type=float, default=150_000.0)
    scan.add_argument("--base-fee-gwei", type=float, default=1.0)
    scan.add_argument("--priority-fee-gwei", type=float, default=0.0)
    scan.add_argument("--native-usd", type=float, default=600.0)
    scan.set_defaults(func=cmd_scan_bsc)

    monitor = sub.add_parser("monitor-bsc",
                             help="poll Pancake/BiSwap arb snapshots")
    monitor.add_argument("--token0", default=WBNB)
    monitor.add_argument("--token1", default=USDT_BSC)
    monitor.add_argument("--symbol0", default="WBNB")
    monitor.add_argument("--symbol1", default="USDT")
    monitor.add_argument("--decimals0", type=int, default=18)
    monitor.add_argument("--decimals1", type=int, default=18)
    monitor.add_argument("--token-in", default="WBNB")
    monitor.add_argument("--max-input", type=float, default=10.0)
    monitor.add_argument("--steps", type=int, default=100)
    monitor.add_argument("--token-in-usd", type=float, default=560.0)
    monitor.add_argument("--rpc", default="")
    monitor.add_argument("--gas-units", type=float, default=150_000.0)
    monitor.add_argument("--base-fee-gwei", type=float, default=1.0)
    monitor.add_argument("--priority-fee-gwei", type=float, default=0.0)
    monitor.add_argument("--native-usd", type=float, default=600.0)
    monitor.add_argument("--iterations", type=int, default=60)
    monitor.add_argument("--interval", type=float, default=5.0)
    monitor.add_argument("--out", default="data/bsc_monitor.jsonl")
    monitor.set_defaults(func=cmd_monitor_bsc)

    triangle = sub.add_parser("scan-triangle-bsc",
                              help="read-only Pancake triangular cycle scan")
    triangle.add_argument("--fee-bps", type=float, default=25.0)
    triangle.add_argument("--max-input", type=float, default=10.0)
    triangle.add_argument("--steps", type=int, default=100)
    triangle.add_argument("--token-in-usd", type=float, default=560.0)
    triangle.add_argument("--rpc", default="")
    triangle.add_argument("--gas-units", type=float, default=250_000.0)
    triangle.add_argument("--base-fee-gwei", type=float, default=1.0)
    triangle.add_argument("--priority-fee-gwei", type=float, default=0.0)
    triangle.add_argument("--native-usd", type=float, default=600.0)
    triangle.set_defaults(func=cmd_scan_triangle_bsc)

    multi = sub.add_parser("scan-triangle-multi-bsc",
                           help="read-only multi-venue triangular scan")
    multi.add_argument("--max-input", type=float, default=10.0)
    multi.add_argument("--steps", type=int, default=100)
    multi.add_argument("--token-in-usd", type=float, default=560.0)
    multi.add_argument("--rpc", default="")
    multi.add_argument("--gas-units", type=float, default=300_000.0)
    multi.add_argument("--base-fee-gwei", type=float, default=1.0)
    multi.add_argument("--priority-fee-gwei", type=float, default=0.0)
    multi.add_argument("--native-usd", type=float, default=600.0)
    multi.set_defaults(func=cmd_scan_triangle_multi_bsc)

    arb = sub.add_parser("arb-v2", help="scan cross-DEX v2 arbitrage")
    arb.add_argument("--token0", required=True)
    arb.add_argument("--token1", required=True)
    arb.add_argument("--a0", type=float, required=True)
    arb.add_argument("--a1", type=float, required=True)
    arb.add_argument("--b0", type=float, required=True)
    arb.add_argument("--b1", type=float, required=True)
    arb.add_argument("--fee-a-bps", type=float, default=30.0)
    arb.add_argument("--fee-b-bps", type=float, default=30.0)
    arb.add_argument("--token-in", required=True)
    arb.add_argument("--max-input", type=float, required=True)
    arb.add_argument("--steps", type=int, default=200)
    arb.add_argument("--token-in-usd", type=float, default=1.0)
    arb.add_argument("--gas-units", type=float, default=180_000.0)
    arb.add_argument("--base-fee-gwei", type=float, default=0.05)
    arb.add_argument("--priority-fee-gwei", type=float, default=0.01)
    arb.add_argument("--native-usd", type=float, default=3_000.0)
    arb.set_defaults(func=cmd_arb_v2)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
