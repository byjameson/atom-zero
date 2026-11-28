"""Build a short-answer Dolly mix for a broader-data instruction run.

Dolly-15k is human-written and covers closed QA, open QA, summaries,
brainstorming and classification. Long contexts and long answers are filtered
so the 63M model and the 256-token window can use them. The held-out split is
internal, not the instruction benchmark.

Usage: python research/build_dolly_mix.py
"""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
SOURCE = Path.home() / (".cache/huggingface/hub/datasets--databricks--"
                        "databricks-dolly-15k/snapshots")
OUT = ROOT / "data/dolly_mix_v1"


def find_source() -> Path:
    candidates = list(SOURCE.glob("*/databricks-dolly-15k.jsonl"))
    if not candidates:
        raise SystemExit("dolly jsonl not found")
    return candidates[0]


def main() -> int:
    path = find_source()
    rows = []
    seen = set()
    for line in path.open(encoding="utf-8"):
        if not line.strip():
            continue
        row = json.loads(line)
        instruction = str(row.get("instruction", "")).strip()
        context = str(row.get("context", "")).strip()
        response = str(row.get("response", "")).strip()
        if not instruction or not response:
            continue
        if not (3 <= len(instruction.split()) <= 40):
            continue
        if not (8 <= len(response.split()) <= 80):
            continue
        if len(context.split()) > 200:
            continue
        user = instruction if not context else f"{instruction}\n\nContext: {context}"
        key = user.lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append({"user": user, "assistant": response,
                     "family": row.get("category", "dolly")})
    rng = random.Random(411)
    rng.shuffle(rows)
    rows = rows[:8000]
    split = int(len(rows) * 0.95)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, chunk in (("train.jsonl", rows[:split]),
                        ("eval.jsonl", rows[split:])):
        with (OUT / name).open("w", encoding="utf-8", newline="\n") as handle:
            for row in chunk:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = Counter(row["family"] for row in rows)
    manifest = {"source": "databricks-dolly-15k", "rows": len(rows),
                "train": split, "eval": len(rows) - split,
                "families": dict(counts), "content_free": True}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2,
                                                  sort_keys=True) + "\n",
                                       encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    print("sample:", rows[0]["user"][:120], "->", rows[0]["assistant"][:120])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
