"""Integrity tests for the v32 eighth-domain (modular exponentiation) data."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research import modpow_tool_tests as modpow_tests
from research.modpow_holdout26 import main as freeze_holdout
from research.modpow_holdout26 import mod_pow
from research.tool_adapter_v28_eightdomain import MODPOW_CODES
from research.tool_adapter_v28_eightdomain import main as build_mix
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "skills_v26"
MIX = ROOT / "data" / "tool_adapter_v28_eightdomain" / "train_mix.jsonl"
RE = re.compile(r"What is (\d+)\^(\d+) mod (\d+)")


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def triples(path: Path) -> set[tuple[int, int, int]]:
    found = set()
    for row in load_rows(path):
        match = RE.search(row["prompt"])
        if match:
            found.add(tuple(int(part) for part in match.groups()))
    return found


def test_holdout26_manifest_and_answers():
    manifest = json.loads(
        (DATA / "holdout26_manifest.json").read_text(encoding="utf-8"))
    path = DATA / "holdout26.jsonl"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == \
        manifest["sha256"]
    rows = load_rows(path)
    assert len(rows) == 100
    for row in rows:
        match = RE.search(row["prompt"])
        assert mod_pow(*(int(part) for part in match.groups())) == \
            row["check"]["value"]


def test_holdout26_is_reproducible(tmp_path):
    assert freeze_holdout(["--data-dir", str(tmp_path)]) == 0
    assert (tmp_path / "holdout26.jsonl").read_bytes() == \
        (DATA / "holdout26.jsonl").read_bytes()
    assert (tmp_path / "modpow_discovery.jsonl").read_bytes() == \
        (DATA / "modpow_discovery.jsonl").read_bytes()


def test_hidden_count_and_code_targets():
    assert len(modpow_tests.HIDDEN) == 28
    public = {tuple(case["args"]) for case in modpow_tests.PUBLIC}
    validation = {tuple(case["args"]) for case in modpow_tests.VALIDATION}
    hidden = {tuple(case["args"]) for case in modpow_tests.HIDDEN}
    blocked = triples(DATA / "holdout26.jsonl") | triples(
        DATA / "modpow_discovery.jsonl")
    trained = set()
    for row in load_rows(MIX):
        if row.get("source") != "modpow_tool":
            continue
        match = re.search(r"Example: (\d+)\^(\d+) mod (\d+) ->",
                          row["messages"][0]["content"])
        if match:
            trained.add(tuple(int(part) for part in match.groups()))
    assert not ((public | validation | hidden) & blocked)
    assert not (hidden & trained)
    assert not (hidden & (public | validation))
    assert not ((public | validation) & trained)
    assert min(t[0] for t in trained) >= 2
    assert max(t[0] for t in trained) <= 50
    assert sum(1 for t in hidden if t[0] > 100) == 26
    assert (0, 0, 99983) in hidden
    assert (0, 12345, 99979) in hidden
    assert (997, 4999, 99991) in hidden
    assert (999, 5000, 99989) in hidden
    for code in MODPOW_CODES:
        for tests in (modpow_tests.PUBLIC, modpow_tests.VALIDATION,
                      modpow_tests.HIDDEN):
            result = run_tests(code, tests, function="mod_pow")
            assert result["passed"] == result["total"]


def test_mix_counts_and_no_holdout_value_leak():
    rows = load_rows(MIX)
    assert len(rows) == 870
    sources = [row["source"] for row in rows]
    assert sources.count("modpow_tool") == 300
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                   "fibonacci_tool", "factorial_tool", "prime_tool"):
        assert sources.count(source) == 60
    assert sources.count("small_tool") == 150
    blocked = triples(DATA / "holdout26.jsonl") | triples(
        DATA / "modpow_discovery.jsonl")
    for row in rows:
        if row["source"] != "modpow_tool":
            continue
        match = re.search(r"Example: (\d+)\^(\d+) mod (\d+) ->",
                          row["messages"][0]["content"])
        assert tuple(int(part) for part in match.groups()) not in blocked


def test_mix_has_no_exact_holdout_prompts():
    blocked = set()
    for filename in ("holdout26.jsonl", "modpow_discovery.jsonl"):
        for row in load_rows(DATA / filename):
            blocked.add(" ".join(row["prompt"].lower().split()))
    for row in load_rows(MIX):
        prompt = " ".join(row["messages"][0]["content"].lower().split())
        assert prompt not in blocked


def test_mix_is_reproducible(tmp_path):
    assert build_mix(["--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "train_mix.jsonl").read_bytes() == MIX.read_bytes()
