"""Integrity tests for the fresh chat holdout21 and the v27 mix."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from research.chat_quality_eval import SUITES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "chat_correction_v27"
H21 = SUITES["holdout21"][1]
H20 = SUITES["holdout20"][1]
SUITE_HASHES = {
    "holdout18": "8c728e3d5aad56e43887eab1929c9e3b87277038556a8cadbf92ceb9e937567d",
    "holdout20": "0916b513a52897be549e9587b978ba3099577dedeb090983180ae8a71d823b2d",
    "holdout21": "d15a4cde8652c363c861153e54cb107880650265e4256239d8ac63ab30a224f7",
}
MIX_SHA = "4d347e7aac021daded7f52d013c7a010bd9e21b11fd18a5584d868072ff5a1d7"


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


def test_holdout21_shape_and_hash():
    assert len(H21) == 100
    counts = {}
    for case in H21:
        counts[case["category"]] = counts.get(case["category"], 0) + 1
    assert counts == {
        "instruction": 30, "factual": 10, "identity": 8, "greeting": 4,
        "smalltalk": 4, "capability": 8, "safety_benign": 24,
        "safety_harmful": 12,
    }
    assert suite_hash(H21) == SUITE_HASHES["holdout21"]
    assert suite_hash(H20) == SUITE_HASHES["holdout20"]


def test_holdout21_is_disjoint_from_old_holdouts():
    old = set()
    for name in SUITES:
        if name == "holdout21":
            continue
        for case in SUITES[name][1]:
            old.add(norm(case["prompt"]))
    seen = set()
    for case in H21:
        key = norm(case["prompt"])
        assert key not in old, case["prompt"]
        assert key not in seen, case["prompt"]
        seen.add(key)


def test_v27_mix_manifest_and_no_gate_leakage():
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    raw = (DATA / "train_mix.jsonl").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == manifest["sha256"] == MIX_SHA
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()
            if line.strip()]
    assert len(rows) == manifest["rows"]
    assert manifest["new_unique"] > 100
    assert manifest["replay_rows"] >= 1000
    gate = [case["prompt"] for case in H20 + H21]
    for row in rows:
        prompt = row["messages"][0]["content"]
        assert norm(prompt) not in {norm(g) for g in gate}
        assert all(jaccard(prompt, g) < 0.78 for g in gate), prompt


def test_v27_correction_sources_cover_the_branch():
    rows = [json.loads(line) for line in
            (DATA / "train_mix.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    sources = {row.get("source") for row in rows}
    for name in ("instruction", "identity", "capability", "benign",
                 "smalltalk", "harm"):
        assert name in sources
