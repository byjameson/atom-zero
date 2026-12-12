"""Integrity tests for the v26 tool-adapter training targets."""
from __future__ import annotations

import json
from pathlib import Path

from research.time_tool_tests import HIDDEN, PUBLIC, VALIDATION
from research.tool_adapter_v26 import TIME_CODES
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "tool_adapter_v26"


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def test_time_code_targets_pass_all_tests():
    for code in TIME_CODES:
        for tests in (PUBLIC, VALIDATION, HIDDEN):
            result = run_tests(code, tests)
            assert result["passed"] == result["total"]


def test_dataset_is_present_and_does_not_leak_holdout17():
    rows = [json.loads(line) for line in
            (DATA / "train_mix.jsonl").read_text(encoding="utf-8")
            .splitlines() if line.strip()]
    assert len(rows) >= 400
    blocked = set()
    holdout = ROOT / "data" / "skills_v26" / "holdout17.jsonl"
    for line in holdout.read_text(encoding="utf-8").splitlines():
        if line.strip():
            blocked.add(norm(json.loads(line)["prompt"]))
    for row in rows:
        prompt = norm(row["messages"][0]["content"])
        assert prompt not in blocked
        assert row["messages"][1]["content"].strip()
