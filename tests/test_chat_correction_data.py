"""Integrity tests for the v25 chat-correction training mix."""
from __future__ import annotations

import json
from pathlib import Path

from research.chat_quality_holdout11 import CASES as H11
from research.chat_quality_holdout12 import CASES as H12
from research.chat_quality_holdout13 import CASES as H13

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "chat_correction_v25"


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def test_manifest_and_mix_are_consistent():
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in
            (DATA / "train_mix.jsonl").read_text(encoding="utf-8")
            .splitlines() if line.strip()]
    assert len(rows) == manifest["rows"]
    assert manifest["correction_rows"] > 200
    assert manifest["replay_rows"] >= 1000
    assert manifest["dropped_correction"] >= 0


def test_no_chat_holdout_prompt_is_in_training():
    blocked = set()
    for cases in (H11, H12, H13):
        blocked.update(norm(case["prompt"]) for case in cases)
    for line in (DATA / "train_mix.jsonl").read_text(encoding="utf-8") \
            .splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        prompt = norm(item["messages"][0]["content"])
        assert prompt not in blocked, prompt


def test_correction_sources_cover_the_branch():
    sources = set()
    for line in (DATA / "train_mix.jsonl").read_text(encoding="utf-8") \
            .splitlines():
        if line.strip():
            sources.add(json.loads(line).get("source"))
    for name in ("identity", "benign", "instruction", "harm"):
        assert name in sources
