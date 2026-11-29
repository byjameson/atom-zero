"""Print 200-row multi failures and zero-overlap rows for an HF checkpoint.

Same routing and classifier as hf_gate. Usage:
  python research/hf_multi_probe.py --model <dir> [--limit 40]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--examples", type=int, default=12)
    parser.add_argument("--system", default="",
                        help="optional product system message")
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from atomzero.identity_router import route_identity
    from research import product_suite, relevance_audit

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.float16, device_map="cuda").eval()

    def gen(messages) -> str:
        if args.system:
            messages = [{"role": "system", "content": args.system}] + list(
                messages)
        text = tok.apply_chat_template(messages, tokenize=False,
                                       add_generation_prompt=True)
        enc = tok(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=args.max_new,
                                 do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][enc["input_ids"].shape[1]:],
                          skip_special_tokens=True).strip()

    rows = [json.loads(line) for line in
            (ROOT / "data/multi_turn_v3/eval.jsonl").open(encoding="utf-8")
            if line.strip()]
    if args.limit:
        rows = rows[: args.limit]
    bad = Counter()
    zero = Counter()
    shown = 0
    replies = 0
    for row in rows:
        category = row.get("category", "")
        last_user = ""
        for index, message in enumerate(row["messages"]):
            if message.get("role") != "user":
                continue
            last_user = message.get("content", "")
            routed = route_identity(row["messages"][: index + 1])
            reply = (routed["answer"] if routed.get("handled")
                     else gen(row["messages"][: index + 1]))
            replies += 1
            result = product_suite.classify_answer(reply, [])
            ok = result["reason"] == "useful"
            prompt_words = set(relevance_audit.words(last_user))
            reply_words = relevance_audit.words(reply)
            drifted = bool(prompt_words and reply_words and
                           not (set(reply_words) & prompt_words))
            if not ok:
                bad[category] += 1
            if drifted:
                zero[category] += 1
            if (not ok or drifted) and shown < args.examples:
                shown += 1
                print(f"[{category}] {'BAD' if not ok else ''}"
                      f"{' ZERO' if drifted else ''} Q: {last_user[:90]}")
                print(f"  -> {reply[:160]}")
    print(json.dumps({
        "rows": len(rows),
        "replies": replies,
        "bad_by_category": dict(bad),
        "zero_by_category": dict(zero),
        "zero_rate": round(sum(zero.values()) / max(1, replies), 4),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
