"""Markdown report for the web3 registry and paper book."""
from __future__ import annotations

import json

from dexresearch.report import build_report


def test_report_renders_counts_and_candidates(tmp_path) -> None:
    registry = {
        "updated": "2026-12-01T15:00:00Z",
        "candidates": {
            "0x1": {"name": "GOOD / USDT", "status": "paper",
                    "metrics": {"trades": 8, "return_pct": 2.5,
                                "profit_factor": 1.5,
                                "max_drawdown_pct": 4.0},
                    "security_reasons": []},
            "0x2": {"name": "WATCH / USDT", "status": "watch",
                    "metrics": {}, "security_reasons": []},
            "0x3": {"name": "BAD / USDT", "status": "rejected",
                    "metrics": {}, "security_reasons": ["mintable"]},
        },
    }
    book = {"equity": 10_250.0,
            "trades": [{"pnl": 150.0}, {"pnl": 100.0}],
            "positions": {}, "last_ts": {}}
    registry_path = tmp_path / "registry.json"
    paper_path = tmp_path / "paper.json"
    registry_path.write_text(json.dumps(registry), encoding="utf-8")
    paper_path.write_text(json.dumps(book), encoding="utf-8")

    text = build_report(registry_path, paper_path)
    assert "Candidates: **3**" in text
    assert "Paper: **1**" in text
    assert "Watch: **1**" in text
    assert "Rejected: **1**" in text
    assert "GOOD / USDT" in text
    assert "$10,250.00" in text
    assert "mintable" in text
    assert "No wallet keys, no signing, no live orders." in text


def test_report_handles_missing_files(tmp_path) -> None:
    text = build_report(tmp_path / "missing.json", tmp_path / "missing2.json")
    assert "Candidates: **0**" in text
    assert "$10,000.00" in text
    assert "No candidates registered yet." in text
