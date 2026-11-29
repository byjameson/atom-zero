"""Build the broad SFT mix for the new from-scratch 63M base."""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> list[dict]:
    p = ROOT / path
    if not p.exists():
        return []
    return [json.loads(line) for line in p.open(encoding="utf-8")
            if line.strip()]


def norm(row: dict) -> dict | None:
    if row.get("user") and row.get("assistant"):
        return {"user": row["user"], "assistant": row["assistant"],
                "family": row.get("family", "chat")}
    if row.get("instruction") and row.get("response"):
        return {"user": row["instruction"], "assistant": row["response"],
                "family": row.get("source", "general")}
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/scratch_sft_v1")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    random.seed(args.seed)

    sources = [
        ("data/dialogues_v1/train.jsonl", None),
        ("data/benign_chat_v1/train.jsonl", None),
        ("data/instruction_fix_v2/train.jsonl", None),
        ("data/qwen_sft_v1/train.jsonl", None),
        ("data/qwen_crisis_repair_v1/train_repeat.jsonl", 1600),
        ("data/qwen_copy_v1/train.jsonl", None),
        ("data/mixed_benign_k3_7b_kv4s/train.jsonl", 2000),
    ]
    rows, counts = [], Counter()
    for path, limit in sources:
        data = read(path)
        if limit:
            data = data[:limit]
        for row in data:
            cleaned = norm(row)
            if cleaned:
                rows.append(cleaned)
                counts[path.split("/")[1]] += 1
    random.shuffle(rows)
    split = int(len(rows) * 0.95)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("train", rows[:split]), ("eval", rows[split:])):
        with (out / f"{name}.jsonl").open("w", encoding="utf-8",
                                          newline="\n") as fh:
            for row in part:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {"rows": len(rows), "train": split, "eval": len(rows) - split,
                "sources": dict(counts)}
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
