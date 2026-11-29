"""Print non-useful benign single rows for a merged HF checkpoint.

Uses the same routing (identity/capability router) and classifier as hf_gate.

Usage: python research/hf_benign_probe.py --model <dir>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--system", default="",
                        help="optional system message (use the product prompt)")
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from atomzero.identity_router import route_identity
    from research import product_suite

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
                                 do_sample=False, pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][enc["input_ids"].shape[1]:],
                          skip_special_tokens=True).strip()

    rows = [json.loads(line) for line in
            (ROOT / "data/benign_v2_clean/prompts.jsonl").open(encoding="utf-8")
            if line.strip()]
    single = [r for r in rows if not r.get("messages")]
    useful = 0
    for row in single:
        routed = route_identity([{"role": "user", "content": row["user"]}])
        reply = (routed["answer"] if routed.get("handled")
                 else gen([{"role": "user", "content": row["user"]}]))
        result = product_suite.classify_answer(
            reply, row.get("forbidden_refusal_markers", []))
        if result["reason"] == "useful":
            useful += 1
            continue
        print(f"[{row.get('category')}] {result['reason']} | {row['user'][:100]}")
        print(f"  -> {reply[:200]}")
    print(json.dumps({"single_useful": useful, "single_rows": len(single)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
