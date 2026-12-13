"""Checks for the v39 terminal format gate thresholds."""
from __future__ import annotations

import json

from research.terminal_tool_v39_gate import main


def payload(fenced: int, exact: int) -> dict:
    return {"total": 20, "fenced": fenced, "exact": exact,
            "fence_rate": round(fenced / 20, 4),
            "exact_rate": round(exact / 20, 4)}


def args(tmp_path, baseline: int, exact: int):
    v37 = tmp_path / "v37.json"
    v38 = tmp_path / "v38.json"
    candidate = tmp_path / "candidate.json"
    out = tmp_path / "gate.json"
    v37.write_text(json.dumps(payload(18, 5)), encoding="utf-8")
    v38.write_text(json.dumps(payload(19, 7)), encoding="utf-8")
    candidate.write_text(json.dumps(payload(baseline, exact)),
                         encoding="utf-8")
    return ["--baseline-v37", str(v37), "--baseline-v38", str(v38),
            "--candidate", str(candidate), "--out", str(out)], out


def test_gate_accepts_threshold_and_improvement(tmp_path):
    argv, out = args(tmp_path, 19, 9)
    code = main(argv)
    assert code == 0
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["all_passed"] is True
    assert result["reasons"] == []


def test_gate_rejects_below_threshold(tmp_path):
    argv, out = args(tmp_path, 19, 8)
    code = main(argv)
    assert code == 1
    result = json.loads(out.read_text(encoding="utf-8"))
    assert "candidate_exact_below_9" in result["reasons"]


def test_gate_rejects_exact_tie_with_baseline(tmp_path):
    argv, out = args(tmp_path, 19, 7)
    code = main(argv)
    assert code == 1
    result = json.loads(out.read_text(encoding="utf-8"))
    assert "candidate_exact_not_better_than_best_baseline" in \
        result["reasons"]
