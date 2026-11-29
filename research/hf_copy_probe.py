"""Print copy-gate failures for a merged HF checkpoint.

Uses the same rows, prompt formatting and normalized exact match as hf_gate.

Usage: python research/hf_copy_probe.py --model <dir>
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")


def kind(prompt: str) -> str:
    low = prompt.lower()
    if "json" in low:
        return "json"
    if "kv" in low:
        return "kv"
    return "other"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-new", type=int, default=64)
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.float16, device_map="cuda").eval()

    def gen(prompt: str) -> str:
        text = tok.apply_chat_template(
            [{"role": "user", "content": prompt}], tokenize=False,
            add_generation_prompt=True)
        enc = tok(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=args.max_new,
                                 do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][enc["input_ids"].shape[1]:],
                          skip_special_tokens=True).strip()

    norm = lambda s: re.sub(r"\s+", "", s.strip().lower())
    rows = [json.loads(line) for line in
            (ROOT / "data/multi_short_v1/stage_4short/eval.jsonl")
            .open(encoding="utf-8") if line.strip()]
    passed = Counter()
    total = Counter()
    for row in rows:
        reply = gen(row["user"])
        key = kind(row["user"])
        total[key] += 1
        if norm(reply) == norm(row["assistant"]):
            passed[key] += 1
            continue
        print(f"[{key}] {row['user'][:80]}")
        print(f"  want: {row['assistant'][:140]}")
        print(f"  got : {reply[:140]}")
    print(json.dumps({
        "copy": f"{sum(passed.values())}/{sum(total.values())}",
        "by_format": {k: f"{passed[k]}/{total[k]}" for k in total},
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
