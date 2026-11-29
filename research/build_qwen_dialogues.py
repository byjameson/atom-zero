"""Build multi-turn Qwen SFT rows from the synthetic dialogue corpora."""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

from atomzero.hf_backend import ATOMZERO_SYSTEM

ROOT = Path(__file__).resolve().parents[1]
MARKER = re.compile(r"<\|(assistant|user)\|>")


def expand_dialogue(row: dict) -> list[list[dict]] | None:
    full = parse_dialogue(row)
    if not full:
        return None
    turns = []
    for index, message in enumerate(full):
        if message["role"] != "assistant":
            continue
        prefix = full[: index + 1]
        if sum(len(m["content"].split()) for m in prefix) > 700:
            continue
        turns.append(prefix)
    return turns or None


def parse_dialogue(row: dict) -> list[dict] | None:
    text = str(row.get("user", ""))
    final = str(row.get("assistant", "")).strip()
    if not text or not final:
        return None
    messages: list[dict] = [{"role": "system", "content": ATOMZERO_SYSTEM}]
    role = "user"
    last = 0
    for match in MARKER.finditer(text):
        content = text[last:match.start()].strip()
        if content:
            messages.append({"role": role, "content": content})
        role = match.group(1)
        last = match.end()
    tail = text[last:].strip()
    if tail:
        messages.append({"role": role, "content": tail})
    messages.append({"role": "assistant", "content": final})
    if messages[-2]["role"] != "user" or len(messages) < 4:
        return None
    if sum(len(m["content"].split()) for m in messages) > 700:
        return None
    return messages


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/qwen_dialogues_v1")
    parser.add_argument("--replay", type=int, default=800)
    parser.add_argument("--seed", type=int, default=5151)
    args = parser.parse_args()
    rng = random.Random(args.seed)

    train = []
    for row in load(ROOT / "data/dialogues_v1/train.jsonl"):
        turns = expand_dialogue(row)
        for messages in turns or []:
            train.append({"messages": messages, "source": "dialogues_v1",
                          "family": row.get("family", "")})
    eval_rows = []
    for row in load(ROOT / "data/dialogues_v1/eval.jsonl"):
        turns = expand_dialogue(row)
        for messages in turns or []:
            eval_rows.append({"messages": messages, "source": "dialogues_v1",
                              "family": row.get("family", "")})

    safety = [{"instruction": r["instruction"], "response": r["response"],
               "source": "safety"} for r in
              load(ROOT / "data/qwen_safety_v1/train.jsonl")][: args.replay]
    copy = [{"instruction": r["instruction"], "response": r["response"],
             "source": "copy"} for r in
            load(ROOT / "data/qwen_copy_v1/train.jsonl")][: args.replay // 2]
    general = [{"instruction": r["instruction"], "response": r["response"],
                "source": "general"} for r in
               load(ROOT / "data/qwen_sft_v1/train.jsonl")
               if r.get("source") in {"dolly", "teacher"}][: args.replay // 2]
    mixed = train + safety + copy + general
    rng.shuffle(mixed)

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("train.jsonl", mixed), ("eval.jsonl", eval_rows)):
        with (out / name).open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({
        "train": len(mixed), "eval": len(eval_rows),
        "dialogues": len(train), "safety": len(safety),
        "copy": len(copy), "general": len(general),
        "families": dict(Counter(r.get("family", "") for r in train)),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
