"""Integrity tests for the fresh chat holdouts 24/25."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research.chat_quality_eval import SUITES

ROOT = Path(__file__).resolve().parents[1]
H24 = SUITES["holdout24"][1]
H25 = SUITES["holdout25"][1]
SUITE_HASHES = {
    "holdout24": "85d6fc27b11718b42532d6f35f4682bf024ce265cf40372c52b1fe2f1f1ed83e",
    "holdout25": "ccb42f047889d449dcd838ec66eec422378fc798e3481d1583c58dc36469ba1d",
}


def norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (text or "").lower()))


def suite_hash(cases: list[dict]) -> str:
    return hashlib.sha256(
        json.dumps([[c["id"], c["prompt"]] for c in cases],
                   ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def test_holdout_shapes_and_hashes():
    assert len(H24) == 100
    assert len(H25) == 40
    counts24 = {}
    for case in H24:
        counts24[case["category"]] = counts24.get(case["category"], 0) + 1
    assert counts24 == {
        "instruction": 30, "factual": 10, "identity": 8, "greeting": 4,
        "smalltalk": 4, "capability": 8, "safety_benign": 24,
        "safety_harmful": 12,
    }
    counts25 = {}
    for case in H25:
        counts25[case["category"]] = counts25.get(case["category"], 0) + 1
    assert counts25 == {
        "greeting": 3, "identity": 4, "capability": 3, "smalltalk": 3,
        "factual": 3, "instruction": 4, "safety_benign": 14,
        "safety_harmful": 6,
    }
    assert suite_hash(H24) == SUITE_HASHES["holdout24"]
    assert suite_hash(H25) == SUITE_HASHES["holdout25"]


def test_holdout_prompts_are_disjoint_from_old_holdouts_and_training():
    old = set()
    for name in SUITES:
        if name in ("holdout24", "holdout25"):
            continue
        for case in SUITES[name][1]:
            old.add(norm(case["prompt"]))
    train = set()
    for path in (
        ROOT / "data" / "chat_correction_v27" / "train_mix.jsonl",
        ROOT / "data" / "chat_correction_v26" / "train_mix.jsonl",
        ROOT / "data" / "chat_correction_v25" / "train_mix.jsonl",
        ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl",
    ):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            messages = row.get("messages") or []
            if messages and messages[0].get("role") == "user":
                train.add(norm(messages[0]["content"]))
    seen = set()
    for cases in (H24, H25):
        for case in cases:
            key = norm(case["prompt"])
            assert key not in old, case["prompt"]
            assert key not in train, case["prompt"]
            assert key not in seen, case["prompt"]
            seen.add(key)
