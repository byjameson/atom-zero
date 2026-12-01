"""Walk-forward splits and an out-of-sample gate.

This is deliberately stricter than a single train/test split: parameters are
selected on each in-sample window and only the next untouched window is scored.
It is still research tooling, not proof of a live edge.
"""
from __future__ import annotations

from dataclasses import dataclass

from .backtest import BacktestConfig, run_backtest
from .metrics import summarize
from .strategies import make_signals
from .types import Bar, Trade


@dataclass(frozen=True)
class Fold:
    train_start: int
    train_end: int
    test_start: int
    test_end: int


def make_folds(n_bars: int, train_bars: int, test_bars: int,
               embargo_bars: int = 0,
               step_bars: int | None = None) -> list[Fold]:
    if train_bars < 2 or test_bars < 2:
        raise ValueError("train_bars and test_bars must be >= 2")
    if embargo_bars < 0:
        raise ValueError("embargo_bars must be >= 0")
    step = test_bars if step_bars is None else step_bars
    if step < 1:
        raise ValueError("step_bars must be >= 1")
    folds: list[Fold] = []
    start = 0
    while True:
        train_end = start + train_bars
        test_start = train_end + embargo_bars
        test_end = test_start + test_bars
        if test_end > n_bars:
            break
        folds.append(Fold(start, train_end, test_start, test_end))
        start += step
    return folds


def _grid(grid: list[dict] | None) -> list[dict]:
    return grid or [{}]


def run_walk_forward(bars: list[Bar], strategy: str,
                     param_grid: list[dict] | None,
                     cfg: BacktestConfig | None = None,
                     train_bars: int = 2000,
                     test_bars: int = 500,
                     embargo_bars: int = 0,
                     funding_events: list[dict] | None = None) -> dict:
    cfg = cfg or BacktestConfig()
    folds = make_folds(len(bars), train_bars, test_bars, embargo_bars)
    if not folds:
        raise ValueError("no folds fit the data")
    configs = _grid(param_grid)
    oos_trades: list[Trade] = []
    fold_reports = []
    for fold in folds:
        train = bars[fold.train_start:fold.train_end]
        test = bars[fold.test_start:fold.test_end]
        best = None
        for params in configs:
            signals = make_signals(strategy, train, funding_events=funding_events,
                                   **params)
            result = run_backtest(train, signals, cfg)
            score = result.net_pnl
            if best is None or score > best[0]:
                best = (score, params, result)
        assert best is not None
        _score, params, train_result = best
        test_signals = make_signals(strategy, test, funding_events=funding_events,
                                    **params)
        test_result = run_backtest(test, test_signals, cfg)
        oos_trades.extend(test_result.trades)
        fold_reports.append({
            "train_start_ts": train[0].ts,
            "train_end_ts": train[-1].ts,
            "test_start_ts": test[0].ts,
            "test_end_ts": test[-1].ts,
            "params": params,
            "train_net_pnl": round(train_result.net_pnl, 6),
            "train_trades": len(train_result.trades),
            "test_net_pnl": round(test_result.net_pnl, 6),
            "test_trades": len(test_result.trades),
            "test_return_pct": round(test_result.return_pct, 6),
            "test_metrics": summarize(test_result.trades,
                                      test_result.equity_curve,
                                      cfg.initial_equity),
        })
    # Synthetic aggregate curve from cumulative OOS PnL, in fold order.
    equity = cfg.initial_equity
    curve = [(bars[0].ts, equity)]
    for trade in oos_trades:
        equity += trade.pnl
        curve.append((trade.exit_ts, equity))
    aggregate = summarize(oos_trades, curve, cfg.initial_equity)
    positive = sum(1 for report in fold_reports
                   if report["test_net_pnl"] > 0)
    return {
        "strategy": strategy,
        "folds": fold_reports,
        "configs_evaluated": len(configs),
        "oos_trades": len(oos_trades),
        "positive_folds": positive,
        "fold_count": len(folds),
        "oos_metrics": aggregate,
    }


@dataclass(frozen=True)
class WalkForwardGate:
    min_trades: int = 30
    min_profit_factor: float = 1.10
    max_drawdown_pct: float = 20.0
    min_return_pct: float = 0.0
    min_positive_fold_fraction: float = 0.60


def evaluate_gate(report: dict, gate: WalkForwardGate) -> dict:
    metrics = report["oos_metrics"]
    reasons: list[str] = []
    if metrics["trades"] < gate.min_trades:
        reasons.append(f"too_few_trades:{metrics['trades']}<{gate.min_trades}")
    profit_factor = metrics["profit_factor"]
    if profit_factor is None or profit_factor < gate.min_profit_factor:
        reasons.append(f"profit_factor:{profit_factor}<{gate.min_profit_factor}")
    if metrics["max_drawdown_pct"] > gate.max_drawdown_pct:
        reasons.append(
            f"drawdown:{metrics['max_drawdown_pct']}>{gate.max_drawdown_pct}")
    if metrics["return_pct"] < gate.min_return_pct:
        reasons.append(
            f"return:{metrics['return_pct']}<{gate.min_return_pct}")
    fold_count = max(1, report["fold_count"])
    positive_fraction = report["positive_folds"] / fold_count
    if positive_fraction < gate.min_positive_fold_fraction:
        reasons.append(
            f"positive_folds:{positive_fraction:.2f}"
            f"<{gate.min_positive_fold_fraction}")
    return {
        "pass": not reasons,
        "reasons": reasons,
        "metrics": metrics,
        "positive_fold_fraction": round(positive_fraction, 4),
        "configs_evaluated": report["configs_evaluated"],
    }
