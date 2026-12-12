"""Integrity tests for the v26 day-of-week data and adapter targets."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from research.date_holdout18 import main as freeze_holdout
from research.date_tool_tests import HIDDEN, PUBLIC, VALIDATION, weekday_of
from research.tool_adapter_v26_dates import DATE_CODES
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "skills_v26"
TRAIN = ROOT / "data" / "tool_adapter_v26_dates" / "train_mix.jsonl"


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def test_date_code_targets_pass_all_tests():
    for code in DATE_CODES:
        for tests in (PUBLIC, VALIDATION, HIDDEN):
            result = run_tests(code, tests, function="weekday_of")
            assert result["passed"] == result["total"]


def test_manifest_hashes_match_frozen_files():
    manifest = json.loads(
        (DATA / "holdout18_manifest.json").read_text(encoding="utf-8"))
    for name in ("holdout18", "discovery"):
        path = DATA / ("holdout18.jsonl" if name == "holdout18"
                       else "date_discovery.jsonl")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == \
            manifest[name]["sha256"]
        assert len(load_rows(path)) == manifest[name]["rows"]


def test_holdout18_is_reproducible(tmp_path):
    assert freeze_holdout(["--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "holdout18.jsonl").read_bytes() == \
        (DATA / "holdout18.jsonl").read_bytes()
    assert (tmp_path / "date_discovery.jsonl").read_bytes() == \
        (DATA / "date_discovery.jsonl").read_bytes()


def test_holdout18_does_not_leak_into_training_prompts():
    holdout = {" ".join(row["prompt"].lower().split())
               for row in load_rows(DATA / "holdout18.jsonl")}
    discovery = {" ".join(row["prompt"].lower().split())
                 for row in load_rows(DATA / "date_discovery.jsonl")}
    for row in load_rows(TRAIN):
        prompt = " ".join(row["messages"][0]["content"].lower().split())
        assert prompt not in holdout
        assert prompt not in discovery


def test_weekday_reference_matches_known_dates():
    assert weekday_of("2026-12-13") == "Sunday"
    assert weekday_of("2000-01-01") == "Saturday"
    assert weekday_of("2024-02-29") == "Thursday"
    assert weekday_of("1900-01-01") == "Monday"
