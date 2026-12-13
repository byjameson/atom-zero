"""Integrity tests for the v27 third-domain (GCD) data."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research import gcd_tool_tests as gcd_tests
from research.adapter_hash import adapter_bundle_sha256
from research.gcd_holdout21 import gcd as reference_gcd
from research.gcd_holdout21 import main as freeze_holdout
from research.tool_adapter_v26_threedomain import GCD_CODES
from research.tool_adapter_v26_threedomain import main as build_mix
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "skills_v26"
MIX = ROOT / "data" / "tool_adapter_v26_threedomain" / "train_mix.jsonl"


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def pairs(path: Path) -> set[tuple[int, int]]:
    values = set()
    for row in load_rows(path):
        match = re.search(
            r"greatest common divisor of (\d+) and (\d+)", row["prompt"])
        if match:
            values.add((int(match.group(1)), int(match.group(2))))
    return values


def test_holdout21_manifest_and_answers():
    manifest = json.loads(
        (DATA / "holdout21_manifest.json").read_text(encoding="utf-8"))
    path = DATA / "holdout21.jsonl"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == \
        manifest["sha256"]
    rows = load_rows(path)
    assert len(rows) == 100
    for row in rows:
        match = re.search(
            r"greatest common divisor of (\d+) and (\d+)", row["prompt"])
        assert reference_gcd(int(match.group(1)),
                             int(match.group(2))) == row["check"]["value"]


def test_holdout21_is_reproducible(tmp_path):
    assert freeze_holdout(["--data-dir", str(tmp_path)]) == 0
    assert (tmp_path / "holdout21.jsonl").read_bytes() == \
        (DATA / "holdout21.jsonl").read_bytes()
    assert (tmp_path / "gcd_discovery.jsonl").read_bytes() == \
        (DATA / "gcd_discovery.jsonl").read_bytes()


def test_hidden_count_and_code_targets():
    assert len(gcd_tests.HIDDEN) == 28
    for code in GCD_CODES:
        for tests in (gcd_tests.PUBLIC, gcd_tests.VALIDATION,
                      gcd_tests.HIDDEN):
            result = run_tests(code, tests, function="gcd")
            assert result["passed"] == result["total"]


def test_mix_counts_and_no_holdout_pair_leak():
    rows = load_rows(MIX)
    assert len(rows) == 650
    sources = [row["source"] for row in rows]
    assert sources.count("gcd_tool") == 300
    assert sources.count("time_tool") == 100
    assert sources.count("date_tool") == 100
    assert sources.count("small_tool") == 150
    blocked = pairs(DATA / "holdout21.jsonl") | pairs(
        DATA / "gcd_discovery.jsonl")
    for row in rows:
        if row["source"] != "gcd_tool":
            continue
        prompt = row["messages"][0]["content"]
        match = re.search(r"Example: (\d+), (\d+) ->", prompt)
        assert (int(match.group(1)), int(match.group(2))) not in blocked
        assert (int(match.group(2)), int(match.group(1))) not in blocked


def test_mix_is_reproducible(tmp_path):
    assert build_mix(["--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "train_mix.jsonl").read_bytes() == MIX.read_bytes()


def test_adapter_bundle_hash_covers_config(tmp_path):
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapter_model.safetensors").write_bytes(b"weights")
    config = adapter / "adapter_config.json"
    config.write_text('{"r": 32}', encoding="utf-8")
    first = adapter_bundle_sha256(adapter)
    config.write_text('{"r": 64}', encoding="utf-8")
    second = adapter_bundle_sha256(adapter)
    assert first and second
    assert first != second
