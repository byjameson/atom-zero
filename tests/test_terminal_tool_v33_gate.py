"""Checks for the v33 terminal format gate thresholds."""
from __future__ import annotations

import json

from research.terminal_tool_v33_gate import main


def payload(fenced: int, exact: int) -> dict:
    return {"total": 18, "fenced": fenced, "exact": exact,
            "fence_rate": round(fenced / 18, 4),
            "exact_rate": round(exact / 18, 4)}


def test_gate_accepts_threshold_and_improvement(tmp_path):
    baseline = tmp_path / "baseline.json"
    candidate = tmp_path / "candidate.json"
    out = tmp_path / "gate.json"
    baseline.write_text(json.dumps(payload(5, 0)), encoding="utf-8")
    candidate.write_text(json.dumps(payload(16, 10)), encoding="utf-8")
    code = main(["--baseline", str(baseline),
                 "--candidate", str(candidate), "--out", str(out)])
    assert code == 0
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["all_passed"] is True
    assert result["reasons"] == []


def test_gate_rejects_below_threshold(tmp_path):
    baseline = tmp_path / "baseline.json"
    candidate = tmp_path / "candidate.json"
    out = tmp_path / "gate.json"
    baseline.write_text(json.dumps(payload(5, 0)), encoding="utf-8")
    candidate.write_text(json.dumps(payload(15, 12)), encoding="utf-8")
    code = main(["--baseline", str(baseline),
                 "--candidate", str(candidate), "--out", str(out)])
    assert code == 1
    result = json.loads(out.read_text(encoding="utf-8"))
    assert "candidate_fence_below_16" in result["reasons"]
