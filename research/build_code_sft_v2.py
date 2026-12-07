"""Build a broader Python code SFT corpus (CodeFeedback + MBPP).

The 732-row MBPP corpus teaches the file-fix format but is too small for a
287M model to learn algorithms. This builder adds Python instruction/code
pairs from ``m-a-p/CodeFeedback-Filtered-Instruction``:

- keep rows whose ``lang`` is python;
- extract the largest fenced code block from the answer;
- drop prose-only answers and rows longer than the 8k tokenizer budget;
- deduplicate by answer hash;
- mix the existing MBPP rows so the file-fix format is not forgotten.

Output rows are plain ``{"user", "assistant", "task"}`` JSONL; the trainer
adds the chat tags.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_code(answer: str) -> str:
    blocks = FENCE.findall(answer or "")
    if not blocks:
        return ""
    return max(blocks, key=len).strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/code_sft_v2")
    parser.add_argument("--limit", type=int, default=8000)
    parser.add_argument("--valid", type=int, default=200)
    parser.add_argument("--max-assistant-tokens", type=int, default=400)
    parser.add_argument("--max-total-tokens", type=int, default=500)
    parser.add_argument("--seed", type=int, default=13)
    args = parser.parse_args(argv)

    from datasets import load_dataset
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(ROOT / "data" / "chat_en_bpe8k.json"))
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)

    ds = load_dataset(
        "m-a-p/CodeFeedback-Filtered-Instruction", split="train")
    rows: list[dict] = []
    seen: set[str] = set()
    for item in ds:
        if str(item.get("lang") or "").lower() != "python":
            continue
        code = extract_code(str(item.get("answer") or ""))
        if len(code) < 20:
            continue
        digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
        if digest in seen:
            continue
        query = str(item.get("query") or "").strip()
        if not query:
            continue
        user = (
            query
            + "\n\nReturn only the complete Python code in one code block."
        )
        n_assistant = len(tok.encode(code).ids)
        if n_assistant > args.max_assistant_tokens:
            continue
        n_total = len(tok.encode(f"<|user|> {user} <|assistant|> {code}").ids)
        if n_total > args.max_total_tokens:
            continue
        seen.add(digest)
        rows.append({"user": user, "assistant": code,
                     "task": "codefeedback_python"})
        if len(rows) >= args.limit:
            break

    mbpp = [
        json.loads(line)
        for line in (ROOT / "data" / "mbpp_code_sft" / "train.jsonl")
        .read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    rng = random.Random(args.seed)
    rng.shuffle(rows)
    valid = rows[: args.valid]
    train = rows[args.valid:] + mbpp
    rng.shuffle(train)

    for name, part in (("train.jsonl", train), ("valid.jsonl", valid)):
        path = out / name
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for row in part:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(name, len(part), path)

    lengths = [len(tok.encode(r["assistant"]).ids) for r in train]
    lengths.sort()
    print("assistant tokens: median", lengths[len(lengths) // 2],
          "p90", lengths[int(len(lengths) * 0.9)], "max", lengths[-1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
