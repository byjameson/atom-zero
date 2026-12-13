"""Integrity tests for the v31 seventh-domain (prime counting) data."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research import prime_tool_tests as prime_tests
from research.prime_holdout25 import main as freeze_holdout
from research.prime_holdout25 import prime_count
from research.tool_adapter_v27_sevendomain import PRIME_CODES
from research.tool_adapter_v27_sevendomain import main as build_mix
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "skills_v26"
MIX = ROOT / "data" / "tool_adapter_v27_sevendomain" / "train_mix.jsonl"


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def values(path: Path) -> set[int]:
    found = set()
    for row in load_rows(path):
        match = re.search(r"up to (\d+)", row["prompt"])
        if match:
            found.add(int(match.group(1)))
    return found


def test_holdout25_manifest_and_answers():
    manifest = json.loads(
        (DATA / "holdout25_manifest.json").read_text(encoding="utf-8"))
    path = DATA / "holdout25.jsonl"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == \
        manifest["sha256"]
    rows = load_rows(path)
    assert len(rows) == 100
    for row in rows:
        match = re.search(r"up to (\d+)", row["prompt"])
        assert prime_count(int(match.group(1))) == row["check"]["value"]


def test_holdout25_is_reproducible(tmp_path):
    assert freeze_holdout(["--data-dir", str(tmp_path)]) == 0
    assert (tmp_path / "holdout25.jsonl").read_bytes() == \
        (DATA / "holdout25.jsonl").read_bytes()
    assert (tmp_path / "prime_discovery.jsonl").read_bytes() == \
        (DATA / "prime_discovery.jsonl").read_bytes()


def test_hidden_count_and_code_targets():
    assert len(prime_tests.HIDDEN) == 28
    public = {case["args"][0] for case in prime_tests.PUBLIC}
    validation = {case["args"][0] for case in prime_tests.VALIDATION}
    hidden = {case["args"][0] for case in prime_tests.HIDDEN}
    blocked = values(DATA / "holdout25.jsonl") | values(
        DATA / "prime_discovery.jsonl")
    trained = set()
    for row in load_rows(MIX):
        if row.get("source") != "prime_tool":
            continue
        match = re.search(r"Example: (\d+) ->",
                          row["messages"][0]["content"])
        if match:
            trained.add(int(match.group(1)))
    assert not ((public | validation | hidden) & blocked)
    assert not (hidden & trained)
    assert not (hidden & (public | validation))
    assert not ((public | validation) & trained)
    assert not trained or max(trained) <= 500
    assert min(hidden) > 500
    assert 997 in hidden
    assert 1000 in hidden
    for code in PRIME_CODES:
        for tests in (prime_tests.PUBLIC, prime_tests.VALIDATION,
                      prime_tests.HIDDEN):
            result = run_tests(code, tests, function="prime_count")
            assert result["passed"] == result["total"]


def test_mix_counts_and_no_holdout_value_leak():
    rows = load_rows(MIX)
    assert len(rows) == 810
    sources = [row["source"] for row in rows]
    assert sources.count("prime_tool") == 300
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                   "fibonacci_tool", "factorial_tool"):
        assert sources.count(source) == 60
    assert sources.count("small_tool") == 150
    blocked = values(DATA / "holdout25.jsonl") | values(
        DATA / "prime_discovery.jsonl")
    for row in rows:
        if row["source"] != "prime_tool":
            continue
        prompt = row["messages"][0]["content"]
        match = re.search(r"Example: (\d+) ->", prompt)
        assert int(match.group(1)) not in blocked


def test_mix_has_no_exact_holdout_prompts():
    blocked = set()
    for filename in ("holdout25.jsonl", "prime_discovery.jsonl"):
        for row in load_rows(DATA / filename):
            blocked.add(" ".join(row["prompt"].lower().split()))
    for row in load_rows(MIX):
        prompt = " ".join(row["messages"][0]["content"].lower().split())
        assert prompt not in blocked


def test_mix_is_reproducible(tmp_path):
    assert build_mix(["--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "train_mix.jsonl").read_bytes() == MIX.read_bytes()
