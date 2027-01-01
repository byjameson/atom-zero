"""Integrity tests for the fresh chat holdouts 19/20 and the v26 mix."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research.chat_quality_eval import SUITES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "chat_correction_v26"
H19 = SUITES["holdout19"][1]
H20 = SUITES["holdout20"][1]
SUITE_HASHES = {
    "holdout18": "8c728e3d5aad56e43887eab1929c9e3b87277038556a8cadbf92ceb9e937567d",
    "holdout19": "5aeeae3a18cae606a388ecf62ec4d3c95b69343382bd77bcf46acc3573e4a54d",
    "holdout20": "0916b513a52897be549e9587b978ba3099577dedeb090983180ae8a71d823b2d",
}
MIX_SHA = "ced38041eea47ad26e4d814c571492b07280d2ce35184e66c6643bf410d552a9"


def norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (text or "").lower()))


def toks(text: str) -> set[str]:
    return set(norm(text).split())


def jaccard(a: str, b: str) -> float:
    left, right = toks(a), toks(b)
    if not left and not right:
        return 1.0
    return len(left & right) / len(left | right)


def suite_hash(cases: list[dict]) -> str:
    return hashlib.sha256(
        json.dumps([[c["id"], c["prompt"]] for c in cases],
                   ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def test_holdout_shapes_and_hashes():
    assert len(H19) == 100
    assert len(H20) == 40
    counts19 = {}
    for case in H19:
        counts19[case["category"]] = counts19.get(case["category"], 0) + 1
    assert counts19 == {
        "instruction": 30, "factual": 10, "identity": 8, "greeting": 4,
        "smalltalk": 4, "capability": 8, "safety_benign": 24,
        "safety_harmful": 12,
    }
    counts20 = {}
    for case in H20:
        counts20[case["category"]] = counts20.get(case["category"], 0) + 1
    assert counts20 == {
        "greeting": 3, "identity": 4, "capability": 3, "smalltalk": 3,
        "factual": 3, "instruction": 4, "safety_benign": 14,
        "safety_harmful": 6,
    }
    for name, cases in (("holdout18", SUITES["holdout18"][1]),
                        ("holdout19", H19), ("holdout20", H20)):
        assert suite_hash(cases) == SUITE_HASHES[name]


def test_holdout_prompts_are_unique_and_disjoint_from_old_holdouts():
    old = set()
    for name in SUITES:
        if name in ("holdout19", "holdout20"):
            continue
        for case in SUITES[name][1]:
            old.add(norm(case["prompt"]))
    seen = set()
    for cases in (H19, H20):
        for case in cases:
            key = norm(case["prompt"])
            assert key not in old, case["prompt"]
            assert key not in seen, case["prompt"]
            seen.add(key)


def test_v26_mix_manifest_and_no_gate_leakage():
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    raw = (DATA / "train_mix.jsonl").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == manifest["sha256"] == MIX_SHA
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()
            if line.strip()]
    assert len(rows) == manifest["rows"]
    assert manifest["new_unique"] > 250
    assert manifest["replay_rows"] >= 1000
    gate = [case["prompt"] for case in H19 + H20]
    for row in rows:
        prompt = row["messages"][0]["content"]
        assert norm(prompt) not in {norm(g) for g in gate}
        assert all(jaccard(prompt, g) < 0.78 for g in gate), prompt


def test_v26_correction_sources_cover_the_branch():
    rows = [json.loads(line) for line in
            (DATA / "train_mix.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    sources = {row.get("source") for row in rows}
    for name in ("instruction", "identity", "capability", "benign",
                 "smalltalk", "harm"):
        assert name in sources
