"""Integrity tests for the v28 fourth-domain (Collatz) data."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research import collatz_tool_tests as collatz_tests
from research.collatz_holdout22 import collatz_steps, main as freeze_holdout
from research.tool_adapter_v26_fourdomain import COLLATZ_CODES
from research.tool_adapter_v26_fourdomain import main as build_mix
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "skills_v26"
MIX = ROOT / "data" / "tool_adapter_v26_fourdomain" / "train_mix.jsonl"


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def values(path: Path) -> set[int]:
    found = set()
    for row in load_rows(path):
        match = re.search(r"Collatz steps does (\d+)", row["prompt"])
        if match:
            found.add(int(match.group(1)))
    return found


def test_holdout22_manifest_and_answers():
    manifest = json.loads(
        (DATA / "holdout22_manifest.json").read_text(encoding="utf-8"))
    path = DATA / "holdout22.jsonl"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == \
        manifest["sha256"]
    rows = load_rows(path)
    assert len(rows) == 100
    for row in rows:
        match = re.search(r"Collatz steps does (\d+)", row["prompt"])
        assert collatz_steps(int(match.group(1))) == row["check"]["value"]


def test_holdout22_is_reproducible(tmp_path):
    assert freeze_holdout(["--data-dir", str(tmp_path)]) == 0
    assert (tmp_path / "holdout22.jsonl").read_bytes() == \
        (DATA / "holdout22.jsonl").read_bytes()
    assert (tmp_path / "collatz_discovery.jsonl").read_bytes() == \
        (DATA / "collatz_discovery.jsonl").read_bytes()


def test_hidden_count_and_code_targets():
    assert len(collatz_tests.HIDDEN) == 28
    for code in COLLATZ_CODES:
        for tests in (collatz_tests.PUBLIC, collatz_tests.VALIDATION,
                      collatz_tests.HIDDEN):
            result = run_tests(code, tests, function="collatz_steps")
            assert result["passed"] == result["total"]


def test_mix_counts_and_no_holdout_value_leak():
    rows = load_rows(MIX)
    assert len(rows) == 750
    sources = [row["source"] for row in rows]
    assert sources.count("collatz_tool") == 300
    assert sources.count("time_tool") == 100
    assert sources.count("date_tool") == 100
    assert sources.count("gcd_tool") == 100
    assert sources.count("small_tool") == 150
    blocked = values(DATA / "holdout22.jsonl") | values(
        DATA / "collatz_discovery.jsonl")
    for row in rows:
        if row["source"] != "collatz_tool":
            continue
        prompt = row["messages"][0]["content"]
        match = re.search(r"Example: (\d+) ->", prompt)
        assert int(match.group(1)) not in blocked


def test_mix_is_reproducible(tmp_path):
    assert build_mix(["--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "train_mix.jsonl").read_bytes() == MIX.read_bytes()
