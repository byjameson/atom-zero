"""Metrics and walk-forward gate behavior."""
from __future__ import annotations

from quantbot.metrics import max_drawdown, summarize
from quantbot.types import Trade
from quantbot.walkforward import WalkForwardGate, evaluate_gate, make_folds


def trade(pnl: float, pct: float) -> Trade:
    return Trade(side=1, entry_ts=1, exit_ts=2, entry_price=100,
                 exit_price=100 + pnl, qty=1, notional=100, fees=0,
                 funding=0, pnl=pnl, pnl_pct_equity=pct, bars_held=1,
                 reason="test")


def test_metrics_profit_factor_and_drawdown() -> None:
    trades = [trade(10, 1), trade(-5, -0.5), trade(10, 1)]
    curve = [(1, 1000), (2, 1010), (3, 1005), (4, 1015)]
    report = summarize(trades, curve, 1000)
    assert report["profit_factor"] == 4.0
    assert report["win_rate"] == 0.666667
    assert report["max_drawdown_pct"] == 0.49505
    assert report["net_pnl"] == 15
    assert max_drawdown([(1, 100), (2, 80)])[0] == 20.0


def test_folds_do_not_overlap_tests() -> None:
    folds = make_folds(1000, 600, 200)
    assert len(folds) == 2
    assert folds[0].test_start == 600
    assert folds[1].test_start == 800
    assert folds[0].test_end == folds[1].test_start


def test_gate_rejects_thin_sample() -> None:
    report = {
        "oos_metrics": {"trades": 5, "profit_factor": 5.0,
                        "max_drawdown_pct": 1.0, "return_pct": 2.0},
        "fold_count": 2, "positive_folds": 2, "configs_evaluated": 3,
    }
    verdict = evaluate_gate(report, WalkForwardGate())
    assert verdict["pass"] is False
    assert any(reason.startswith("too_few_trades") for reason in verdict["reasons"])


def test_gate_accepts_clean_sample() -> None:
    report = {
        "oos_metrics": {"trades": 100, "profit_factor": 1.5,
                        "max_drawdown_pct": 5.0, "return_pct": 3.0},
        "fold_count": 4, "positive_folds": 3, "configs_evaluated": 3,
    }
    verdict = evaluate_gate(report, WalkForwardGate())
    assert verdict["pass"] is True
