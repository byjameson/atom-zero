"""Compare multi-turn replies with and without a system message."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
DEFAULT_SYSTEM = (
    "You are Atom Zero, a concise local assistant created by Gokhan Cava. "
    "Answer the user's latest question directly and stay on the topic of the "
    "conversation. Be specific; do not add unrelated warnings or generic filler.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--category", default="",
                        help="only rows with this category")
    parser.add_argument("--max-new", type=int, default=80)
    parser.add_argument("--system", default=DEFAULT_SYSTEM)
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.float16, device_map="cuda").eval()

    def gen(messages, system: str) -> str:
        chat = ([{"role": "system", "content": system}] + messages
                if system else messages)
        text = tok.apply_chat_template(chat, tokenize=False,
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
    if args.category:
        rows = [row for row in rows
                if row.get("category") == args.category]
    rows = rows[: args.limit]
    for row in rows:
        messages = row["messages"]
        # Use the final user turn so the comparison is about the follow-up.
        last = max(i for i, m in enumerate(messages) if m.get("role") == "user")
        prompt = messages[: last + 1]
        print(f"[{row.get('category')}] {messages[last]['content'][:100]}")
        print("  without:", gen(prompt, "")[:220])
        print("  with   :", gen(prompt, args.system)[:220])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
