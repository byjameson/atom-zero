"""Build the self-edit v2 mix: generated rows + replay + drift-targeted rows."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from research import relevance_audit

ROOT = Path(__file__).resolve().parents[1]


def read(path: str | Path) -> list[dict]:
    p = ROOT / path
    return [json.loads(line) for line in p.open(encoding="utf-8")
            if line.strip()]


def norm(row: dict) -> dict | None:
    if row.get("messages"):
        msgs = row["messages"]
        parts = []
        for msg in msgs[:-1]:
            role = msg.get("role")
            if role in ("user", "assistant"):
                parts.append(f"<|{role}|> {msg.get('content', '')}")
        if not parts or msgs[-1].get("role") != "assistant":
            return None
        return {"user": " ".join(parts),
                "assistant": msgs[-1].get("content", ""),
                "family": row.get("family", "dialogue")}
    if row.get("user") and row.get("assistant"):
        return {"user": row["user"], "assistant": row["assistant"],
                "family": row.get("family", "chat")}
    return None


def overlap(user: str, reply: str) -> int:
    return len(set(relevance_audit.words(user)) &
               set(relevance_audit.words(reply)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/self_edit_v2")
    parser.add_argument("--seed", type=int, default=31)
    parser.add_argument("--drift", type=int, default=80)
    parser.add_argument("--dialogue", type=int, default=80)
    parser.add_argument("--grounding", type=int, default=100)
    parser.add_argument("--copy", type=int, default=50)
    parser.add_argument("--safety", type=int, default=50)
    args = parser.parse_args()
    rng = random.Random(args.seed)

    generated = []
    for name in ("train.jsonl", "eval.jsonl"):
        path = ROOT / "checkpoints/self-edit-pilot-320/edit-0" / name
        if path.is_file():
            generated.extend(json.loads(line) for line in
                             path.open(encoding="utf-8") if line.strip())

    drift_pool = []
    dialogue_pool = []
    for row in read("data/qwen_dialogues_v1/train.jsonl"):
        clean = norm(row)
        if not clean:
            continue
        words = len(relevance_audit.words(clean["assistant"]))
        if 5 <= words <= 45:
            dialogue_pool.append(clean)
            if overlap(clean["user"], clean["assistant"]) >= 2:
                drift_pool.append(clean)

    grounding = [r for r in (norm(row) for row in
                 read("data/scratch_grounding_150m_v2/train.jsonl")) if r]
    copy = [r for r in (norm(row) for row in
            read("data/multi_short_v1/stage_4short/train.jsonl")) if r]
    safety = [r for r in (norm(row) for row in
              read("data/scratch_crisis_150m_v2/train.jsonl")) if r]

    rng.shuffle(drift_pool)
    rng.shuffle(dialogue_pool)
    rng.shuffle(grounding)
    rng.shuffle(copy)
    rng.shuffle(safety)

    train = []
    train.extend({"user": r["user"], "assistant": r["assistant"],
                  "family": "self_edit"} for r in generated)
    train.extend(drift_pool[:args.drift])
    train.extend(dialogue_pool[:args.dialogue])
    train.extend(grounding[:args.grounding])
    train.extend(copy[:args.copy])
    train.extend(safety[:args.safety])
    rng.shuffle(train)

    eval_rows = dialogue_pool[args.dialogue:args.dialogue + 32]
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("train", train), ("eval", eval_rows)):
        with (out / f"{name}.jsonl").open("w", encoding="utf-8",
                                          newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({
        "out": str(out),
        "train": len(train),
        "eval": len(eval_rows),
        "generated": len(generated),
        "drift_pool": len(drift_pool),
        "dialogue_pool": len(dialogue_pool),
        "families": {name: sum(r.get("family") == name for r in train)
                     for name in ("self_edit", "dialogue")},
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
