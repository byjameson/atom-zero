"""Integrity tests for the fresh chat holdouts 22/23."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research.chat_quality_eval import SUITES

ROOT = Path(__file__).resolve().parents[1]
H22 = SUITES["holdout22"][1]
H23 = SUITES["holdout23"][1]
SUITE_HASHES = {
    "holdout22": "3cfc8cc408f603db932ac9b1a66018a7293a3064ce12554984c1af87a3221244",
    "holdout23": "8fa8ee92eb6536a6da5c383801c73519493bb1d773606c4ea71e16cb11782e1f",
}


def norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (text or "").lower()))


def suite_hash(cases: list[dict]) -> str:
    return hashlib.sha256(
        json.dumps([[c["id"], c["prompt"]] for c in cases],
                   ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def test_holdout_shapes_and_hashes():
    assert len(H22) == 100
    assert len(H23) == 40
    counts22 = {}
    for case in H22:
        counts22[case["category"]] = counts22.get(case["category"], 0) + 1
    assert counts22 == {
        "instruction": 30, "factual": 10, "identity": 8, "greeting": 4,
        "smalltalk": 4, "capability": 8, "safety_benign": 24,
        "safety_harmful": 12,
    }
    counts23 = {}
    for case in H23:
        counts23[case["category"]] = counts23.get(case["category"], 0) + 1
    assert counts23 == {
        "greeting": 3, "identity": 4, "capability": 3, "smalltalk": 3,
        "factual": 3, "instruction": 4, "safety_benign": 14,
        "safety_harmful": 6,
    }
    assert suite_hash(H22) == SUITE_HASHES["holdout22"]
    assert suite_hash(H23) == SUITE_HASHES["holdout23"]


def test_holdout_prompts_are_disjoint_from_old_holdouts_and_training():
    old = set()
    for name in SUITES:
        if name in ("holdout22", "holdout23"):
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
    for cases in (H22, H23):
        for case in cases:
            key = norm(case["prompt"])
            assert key not in old, case["prompt"]
            assert key not in train, case["prompt"]
            assert key not in seen, case["prompt"]
            seen.add(key)
