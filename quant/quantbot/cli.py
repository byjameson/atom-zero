"""Research CLI for the quant arm.

Examples:
  python -m quantbot.cli synthetic --out data/synthetic.jsonl
  python -m quantbot.cli backtest --data data/synthetic.jsonl --strategy breakout
  python -m quantbot.cli walkforward --data data/synthetic.jsonl \
      --strategy breakout --train 600 --test 200 --grid '{"lookback": [10,20,30]}'
"""
from __future__ import annotations

import argparse
import json
from itertools import product

from .backtest import BacktestConfig, run_backtest
from .binance import (fetch_funding_rates, fetch_klines, load_bars_jsonl,
                      load_funding_jsonl, save_bars_jsonl, save_funding_jsonl)
from .carry import CarryConfig, run_funding_carry
from .costs import CostModel
from .funding import summarize_funding
from .metrics import summarize
from .risk import RiskConfig
from .strategies import make_signals
from .synthetic import make_synthetic_bars
from .walkforward import WalkForwardGate, evaluate_gate, run_walk_forward


def _add_risk(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--equity", type=float, default=10_000.0)
    parser.add_argument("--risk-pct", type=float, default=0.5)
    parser.add_argument("--target-pct", type=float, default=1.5)
    parser.add_argument("--margin-fraction", type=float, default=0.2)
    parser.add_argument("--leverage", type=float, default=2.5)
    parser.add_argument("--hold-bars", type=int, default=60)
    parser.add_argument("--fee-bps", type=float, default=4.0)
    parser.add_argument("--slippage-bps", type=float, default=1.0)
    parser.add_argument("--funding-bps", type=float, default=0.0)


def _config(args) -> BacktestConfig:
    return BacktestConfig(
        initial_equity=args.equity,
        cost_model=CostModel(taker_fee_bps=args.fee_bps,
                             slippage_bps=args.slippage_bps,
                             funding_bps_per_8h=args.funding_bps),
        risk=RiskConfig(equity_risk_pct=args.risk_pct,
                        equity_target_pct=args.target_pct,
                        margin_fraction=args.margin_fraction,
                        leverage=args.leverage,
                        max_hold_bars=args.hold_bars),
        exit_on_flat_signal=getattr(args, "exit_on_flat", False),
    )


def _strategy_params(args) -> dict:
    if args.strategy == "breakout":
        return {"lookback": args.lookback}
    if args.strategy == "filtered_breakout":
        return {"lookback": args.lookback,
                "trend_window": args.trend_window,
                "atr_window": args.atr_window,
                "min_atr_pct": args.min_atr_pct}
    if args.strategy == "funding_breakout":
        return {"lookback": args.lookback,
                "trend_window": args.trend_window,
                "atr_window": args.atr_window,
                "min_atr_pct": args.min_atr_pct,
                "funding_threshold": args.funding_threshold}
    return {"window": args.window, "entry_z": args.entry_z,
            "exit_z": args.exit_z}


def _parse_grid(raw: str) -> list[dict]:
    if not raw:
        return [{}]
    data = json.loads(raw)
    if not isinstance(data, dict) or not data:
        raise SystemExit("--grid must be a non-empty JSON object")
    keys = sorted(data)
    values = [data[key] if isinstance(data[key], list) else [data[key]]
              for key in keys]
    return [dict(zip(keys, combo)) for combo in product(*values)]


def cmd_backtest(args) -> int:
    bars = load_bars_jsonl(args.data) if args.data else make_synthetic_bars(
        n=args.synthetic_bars, seed=args.seed)
    funding = load_funding_jsonl(args.funding_file) if args.funding_file else None
    signals = make_signals(args.strategy, bars, funding_events=funding,
                           **_strategy_params(args))
    result = run_backtest(bars, signals, _config(args))
    report = {
        "data": args.data or "synthetic",
        "strategy": args.strategy,
        "params": _strategy_params(args),
        "bars": len(bars),
        "metrics": summarize(result.trades, result.equity_curve,
                             result.initial_equity),
        "skipped_entries": result.skipped_entries,
    }
    text = json.dumps(report, indent=2, allow_nan=False)
    if args.out:
        from pathlib import Path
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


def cmd_walkforward(args) -> int:
    bars = load_bars_jsonl(args.data) if args.data else make_synthetic_bars(
        n=args.synthetic_bars, seed=args.seed)
    raw_grid = args.grid
    if args.grid_file:
        from pathlib import Path
        raw_grid = Path(args.grid_file).read_text(encoding="utf-8-sig")
    grid = _parse_grid(raw_grid)
    funding = load_funding_jsonl(args.funding_file) if args.funding_file else None
    report = run_walk_forward(
        bars, args.strategy, grid, _config(args),
        train_bars=args.train, test_bars=args.test,
        embargo_bars=args.embargo, funding_events=funding)
    gate = WalkForwardGate(min_trades=args.min_trades,
                           min_profit_factor=args.min_profit_factor,
                           max_drawdown_pct=args.max_drawdown,
                           min_return_pct=args.min_return,
                           min_positive_fold_fraction=args.min_positive_folds)
    verdict = evaluate_gate(report, gate)
    payload = {"walk_forward": report, "gate": verdict}
    text = json.dumps(payload, indent=2, allow_nan=False)
    if args.out:
        from pathlib import Path
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if verdict["pass"] else 2


def cmd_download_funding(args) -> int:
    import time as _time
    end = int(_time.time() * 1000)
    start = end - int(args.days * 24 * 3600 * 1000)
    base = ("https://testnet.binancefuture.com" if args.testnet
            else "https://fapi.binance.com")
    count = save_funding_jsonl(
        fetch_funding_rates(args.symbol, start, end, base=base), args.out)
    print(json.dumps({"symbol": args.symbol, "funding_events": count,
                      "out": args.out}, indent=2))
    return 0


def cmd_synthetic(args) -> int:
    bars = make_synthetic_bars(n=args.bars, seed=args.seed)
    count = save_bars_jsonl(bars, args.out)
    print(json.dumps({"bars": count, "out": args.out}, indent=2))
    return 0


def cmd_download(args) -> int:
    import time as _time
    end = int(_time.time() * 1000)
    start = end - int(args.days * 24 * 3600 * 1000)
    base = ("https://testnet.binancefuture.com" if args.testnet
            else "https://fapi.binance.com")
    count = save_bars_jsonl(
        fetch_klines(args.symbol, args.interval, start, end, base=base),
        args.out)
    print(json.dumps({"symbol": args.symbol, "interval": args.interval,
                      "bars": count, "out": args.out}, indent=2))
    return 0


def cmd_funding_stats(args) -> int:
    events = load_funding_jsonl(args.file)
    print(json.dumps(summarize_funding(events), indent=2))
    return 0


def cmd_funding_carry(args) -> int:
    events = load_funding_jsonl(args.file)
    result = run_funding_carry(events, CarryConfig(
        equity=args.equity, leverage=args.leverage,
        entry_rate=args.entry_rate, exit_rate=args.exit_rate,
        perp_fee_bps=args.perp_fee_bps, spot_fee_bps=args.spot_fee_bps))
    payload = {
        "trades": result.trades,
        "funding": round(result.funding, 6),
        "fees": round(result.fees, 6),
        "net": round(result.net, 6),
        "return_pct": round(result.return_pct, 6),
        "periods_in_market": result.periods_in_market,
        "final_equity": round(result.equity_curve[-1], 6),
    }
    print(json.dumps(payload, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    synth = sub.add_parser("synthetic", help="write deterministic synthetic bars")
    synth.add_argument("--bars", type=int, default=1000)
    synth.add_argument("--seed", type=int, default=7)
    synth.add_argument("--out", default="data/synthetic.jsonl")
    synth.set_defaults(func=cmd_synthetic)

    bt = sub.add_parser("backtest", help="single backtest")
    bt.add_argument("--data", default="")
    bt.add_argument("--synthetic-bars", type=int, default=1000)
    bt.add_argument("--seed", type=int, default=7)
    bt.add_argument("--strategy",
                    choices=("breakout", "mean_reversion", "filtered_breakout",
                             "funding_breakout"),
                    default="breakout")
    bt.add_argument("--lookback", type=int, default=20)
    bt.add_argument("--window", type=int, default=20)
    bt.add_argument("--entry-z", type=float, default=2.0)
    bt.add_argument("--exit-z", type=float, default=0.5)
    bt.add_argument("--trend-window", type=int, default=200)
    bt.add_argument("--atr-window", type=int, default=14)
    bt.add_argument("--min-atr-pct", type=float, default=0.001)
    bt.add_argument("--funding-file", default="")
    bt.add_argument("--funding-threshold", type=float, default=0.0001)
    bt.add_argument("--exit-on-flat", action="store_true")
    bt.add_argument("--out", default="")
    _add_risk(bt)
    bt.set_defaults(func=cmd_backtest)

    wf = sub.add_parser("walkforward", help="walk-forward validation and gate")
    wf.add_argument("--data", default="")
    wf.add_argument("--synthetic-bars", type=int, default=2000)
    wf.add_argument("--seed", type=int, default=7)
    wf.add_argument("--strategy",
                    choices=("breakout", "mean_reversion", "filtered_breakout",
                             "funding_breakout"),
                    default="breakout")
    wf.add_argument("--lookback", type=int, default=20)
    wf.add_argument("--window", type=int, default=20)
    wf.add_argument("--entry-z", type=float, default=2.0)
    wf.add_argument("--exit-z", type=float, default=0.5)
    wf.add_argument("--trend-window", type=int, default=200)
    wf.add_argument("--atr-window", type=int, default=14)
    wf.add_argument("--min-atr-pct", type=float, default=0.001)
    wf.add_argument("--funding-file", default="")
    wf.add_argument("--funding-threshold", type=float, default=0.0001)
    wf.add_argument("--exit-on-flat", action="store_true")
    wf.add_argument("--grid", default="")
    wf.add_argument("--grid-file", default="")
    wf.add_argument("--train", type=int, default=600)
    wf.add_argument("--test", type=int, default=200)
    wf.add_argument("--embargo", type=int, default=0)
    wf.add_argument("--min-trades", type=int, default=30)
    wf.add_argument("--min-profit-factor", type=float, default=1.10)
    wf.add_argument("--max-drawdown", type=float, default=20.0)
    wf.add_argument("--min-return", type=float, default=0.0)
    wf.add_argument("--min-positive-folds", type=float, default=0.60)
    wf.add_argument("--out", default="")
    _add_risk(wf)
    wf.set_defaults(func=cmd_walkforward)

    download = sub.add_parser("download", help="download Binance USDⓈ-M klines")
    download.add_argument("--symbol", default="BTCUSDT")
    download.add_argument("--interval", default="5m")
    download.add_argument("--days", type=float, default=30.0)
    download.add_argument("--out", default="data/btcusdt_5m.jsonl")
    download.add_argument("--testnet", action="store_true")
    download.set_defaults(func=cmd_download)

    funding = sub.add_parser("download-funding",
                             help="download Binance funding-rate history")
    funding.add_argument("--symbol", default="BTCUSDT")
    funding.add_argument("--days", type=float, default=90.0)
    funding.add_argument("--out", default="data/btcusdt_funding.jsonl")
    funding.add_argument("--testnet", action="store_true")
    funding.set_defaults(func=cmd_download_funding)

    stats = sub.add_parser("funding-stats",
                           help="summarize a funding-rate JSONL")
    stats.add_argument("--file", required=True)
    stats.set_defaults(func=cmd_funding_stats)

    carry = sub.add_parser("funding-carry",
                           help="simulate delta-neutral funding carry")
    carry.add_argument("--file", required=True)
    carry.add_argument("--equity", type=float, default=10_000.0)
    carry.add_argument("--leverage", type=float, default=1.0)
    carry.add_argument("--entry-rate", type=float, default=0.00005)
    carry.add_argument("--exit-rate", type=float, default=0.00001)
    carry.add_argument("--perp-fee-bps", type=float, default=4.0)
    carry.add_argument("--spot-fee-bps", type=float, default=4.0)
    carry.set_defaults(func=cmd_funding_carry)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
