"""Check whether the v2 code SFT corpus leaks the OOD MBPP tasks.

Compares MBPP 11-40 (OOD-A) and 41-70 (OOD-B) prompts/solutions against the
20k CodeFeedback + MBPP + repair rows with normalized token Jaccard and exact
normalized code matching.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z0-9_]+")
CODE_WS = re.compile(r"\s+")


def words(text: str) -> set[str]:
    return set(WORD.findall((text or "").lower()))


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def norm_code(code: str) -> str:
    return CODE_WS.sub(" ", (code or "").strip().lower())


def main() -> int:
    rows = []
    for name in ("data/code_sft_v2_20k/train.jsonl",
                 "data/repair_sft/train.jsonl"):
        rows += [json.loads(line) for line in
                 (ROOT / name).read_text(encoding="utf-8").splitlines()
                 if line.strip()]
    print("corpus rows", len(rows))
    prompts = [words(str(r.get("user", ""))) for r in rows]
    codes = {norm_code(str(r.get("assistant", ""))) for r in rows}

    mbpp = list(load_dataset(
        "google-research-datasets/mbpp", "full", split="test"))
    for label, start, count in (("OOD-A", 0, 30), ("OOD-B", 30, 30)):
        hits = []
        best = []
        for row in mbpp[start:start + count]:
            task = words(str(row.get("text", "")))
            score = max((jaccard(task, p) for p in prompts), default=0.0)
            code_hit = norm_code(str(row.get("code", ""))) in codes
            if score >= 0.6 or code_hit:
                hits.append((row["task_id"], round(score, 3), code_hit))
            best.append(score)
        best.sort(reverse=True)
        print(label, "leak_hits", hits)
        print(label, "top_jaccard", [round(x, 3) for x in best[:10]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
