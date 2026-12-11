"""Integrity checks for the frozen v13 format mix."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from research import check_instruction_v13_mix
from research.instruction_rejection import check_reply

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "instruction_rejection_v13"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
EXPECTED_SHA = "457de89a4e4db6b37f51c0956fd9482f9ec4ec86650fe433b6ef221fd3e05758"


def test_mix_passes_frozen_checker():
    assert check_instruction_v13_mix.main() == 0


def test_manifest_sha_and_counts():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    digest = hashlib.sha256(MIX.read_bytes()).hexdigest()
    assert digest == manifest["sha256"] == EXPECTED_SHA
    assert manifest["total"] == 4717
    assert manifest["new_rows"] == 1600
    assert manifest["by_family"] == {
        "json_keys": 320, "max_words": 320, "contains_all": 320,
        "bullet_count": 320, "starts_with": 320,
    }
    for family, count in manifest["unique_answers_by_family"].items():
        assert count == 320, family


def test_every_v13_answer_passes_its_rule():
    rows = [json.loads(line) for line in MIX.read_text(
        encoding="utf-8").splitlines() if line.strip()]
    new = [row for row in rows if row.get("source") == "v13_format"]
    assert len(new) == 1600
    for row in new:
        ok, note = check_reply(
            {"type": row["type"], "check": row.get("check") or {}},
            row["messages"][1]["content"])
        assert ok, (row["type"], note)
