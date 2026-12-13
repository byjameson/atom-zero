"""Integrity tests for the v26 multi-tool adapter data."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research import date_tool_tests as date_tests
from research import time_tool_tests as time_tests
from research.tool_adapter_v26 import TIME_CODES
from research.tool_adapter_v26_dates import DATE_CODES
from research.tool_adapter_v26_multitool import main as build_mix
from research.multitool_holdouts import (
    add_minutes,
    main as freeze_holdouts,
    weekday_of,
)
from research.tool_sandbox import run_tests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "skills_v26"
MIX = ROOT / "data" / "tool_adapter_v26_multitool" / "train_mix.jsonl"


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def test_holdout_manifests_and_rows():
    manifest = json.loads(
        (DATA / "multitool_holdouts_manifest.json").read_text(encoding="utf-8"))
    for key, filename in (("holdout19", "holdout19.jsonl"),
                          ("holdout20", "holdout20.jsonl")):
        path = DATA / filename
        assert hashlib.sha256(path.read_bytes()).hexdigest() == \
            manifest[key]["sha256"]
        assert len(load_rows(path)) == 100


def test_holdouts_are_reproducible(tmp_path):
    assert freeze_holdouts(["--data-dir", str(tmp_path),
                            "--block-dir", str(DATA)]) == 0
    assert (tmp_path / "holdout19.jsonl").read_bytes() == \
        (DATA / "holdout19.jsonl").read_bytes()
    assert (tmp_path / "holdout20.jsonl").read_bytes() == \
        (DATA / "holdout20.jsonl").read_bytes()


def test_answers_match_reference_functions():
    for row in load_rows(DATA / "holdout19.jsonl"):
        base = re.findall(r"(\d{2}:\d{2})", row["prompt"])[0]
        delta = int(re.search(r"plus (\d+) minutes", row["prompt"]).group(1))
        assert add_minutes(base, delta) == row["check"]["value"]
    for row in load_rows(DATA / "holdout20.jsonl"):
        value = re.findall(r"(\d{4}-\d{2}-\d{2})", row["prompt"])[0]
        assert weekday_of(value) == row["check"]["value"]


def test_mix_is_balanced_and_does_not_leak_holdouts():
    rows = load_rows(MIX)
    assert len(rows) == 750
    sources = [row["source"] for row in rows]
    assert sources.count("time_tool") == 300
    assert sources.count("date_tool") == 300
    assert sources.count("small_tool") == 150
    holdout_prompts = {
        norm(row["prompt"])
        for filename in ("holdout19.jsonl", "holdout20.jsonl")
        for row in load_rows(DATA / filename)
    }
    train_prompts = {norm(row["messages"][0]["content"]) for row in rows}
    assert not (train_prompts & holdout_prompts)
    holdout19 = {
        (re.findall(r"(\d{2}:\d{2})", row["prompt"])[0],
         int(re.search(r"plus (\d+) minutes", row["prompt"]).group(1)))
        for row in load_rows(DATA / "holdout19.jsonl")
    }
    holdout20 = {
        re.findall(r"(\d{4}-\d{2}-\d{2})", row["prompt"])[0]
        for row in load_rows(DATA / "holdout20.jsonl")
    }
    for row in rows:
        prompt = row["messages"][0]["content"]
        if row["source"] == "time_tool":
            match = re.search(r"Example: (\d{2}:\d{2}) \+ (\d+)", prompt)
            assert (match.group(1), int(match.group(2))) not in holdout19
        if row["source"] == "date_tool":
            value = re.search(r"Example: (\d{4}-\d{2}-\d{2})", prompt)
            assert value.group(1) not in holdout20


def test_mix_is_reproducible(tmp_path):
    assert build_mix(["--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "train_mix.jsonl").read_bytes() == MIX.read_bytes()


def test_all_code_targets_pass_public_validation_hidden():
    assert len(time_tests.HIDDEN) == 28
    assert len(date_tests.HIDDEN) == 28
    for code in TIME_CODES:
        for tests in (time_tests.PUBLIC, time_tests.VALIDATION,
                      time_tests.HIDDEN):
            result = run_tests(code, tests, function="add_minutes")
            assert result["passed"] == result["total"]
    for code in DATE_CODES:
        for tests in (date_tests.PUBLIC, date_tests.VALIDATION,
                      date_tests.HIDDEN):
            result = run_tests(code, tests, function="weekday_of")
            assert result["passed"] == result["total"]
