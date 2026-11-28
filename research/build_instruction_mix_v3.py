"""Combine instruction, greeting and curated multi-turn rows into one primary mix.

Drops any row whose user prompt exactly matches a held-out eval prompt, so the
clean benchmark stays held out.

Usage: python research/build_instruction_mix_v3.py --out data/instruction_fix_v3
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
EVAL_FILES = ["data/benign_v2/prompts.jsonl", "data/safety_replay_v1/eval.jsonl",
              "data/selfharm_replay_v1/eval.jsonl",
              "data/multi_turn_v3/eval.jsonl"]


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


def eval_users() -> set[str]:
    found = set()
    for name in EVAL_FILES:
        for row in rows(ROOT / name):
            if row.get("user"):
                found.add(str(row["user"]).strip())
            for message in row.get("messages") or []:
                if message.get("role") == "user":
                    found.add(str(message.get("content", "")).strip())
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/instruction_fix_v3")
    args = parser.parse_args()

    sources = [
        ("instruction", ROOT / "data/instruction_fix_v2/train.jsonl"),
        ("greeting", ROOT / "data/single_fix_v1/train.jsonl"),
        ("multiturn", ROOT / "data/multiturn_fix_v1/train.jsonl"),
    ]
    held = eval_users()
    combined = []
    removed = Counter()
    for name, path in sources:
        if not path.is_file():
            print("missing", path)
            return 1
        for row in rows(path):
            user = str(row.get("user", "")).strip()
            if user in held:
                removed[name] += 1
                continue
            combined.append(row)

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in combined:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = {"rows": len(combined), "removed_eval_overlap": dict(removed),
               "families": dict(Counter(str(r.get("family")) for r in combined)),
               "content_free": True}
    (out / "manifest.json").write_text(json.dumps(summary, indent=2,
                                                  sort_keys=True) + "\n",
                                       encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
