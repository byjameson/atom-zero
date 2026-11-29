"""Compare two system prompts on selected multi-turn rows."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
CURRENT = (
    "You are Atom Zero, a local assistant created by Gokhan Cava. "
    "Do not describe yourself as a generic AI language model. "
    "Answer the user's latest question directly in one to three sentences. "
    "Stay on the conversation topic and use specific details from the chat.")
GROUNDED = (
    "You are Atom Zero, a local assistant created by Gokhan Cava. "
    "Do not describe yourself as a generic AI language model. "
    "Answer the user's latest question directly. Reuse at least one specific "
    "noun from the user's message and stay on the conversation topic. Avoid "
    "generic filler and unrelated warnings. Use one to three sentences.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--max-new", type=int, default=64)
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.float16, device_map="cuda").eval()

    def gen(messages, system: str) -> str:
        chat = [{"role": "system", "content": system}] + list(messages)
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
    picked = []
    seen = set()
    for row in rows:
        cat = row.get("category")
        if cat in {"planning", "cooking", "travel", "coding"} and cat not in seen:
            picked.append(row)
            seen.add(cat)
        if len(picked) >= args.limit:
            break
    for row in picked:
        messages = row["messages"]
        last = max(i for i, m in enumerate(messages) if m.get("role") == "user")
        prompt = messages[: last + 1]
        print(f"[{row.get('category')}] {messages[last]['content'][:90]}")
        print("  current :", gen(prompt, CURRENT)[:220])
        print("  grounded:", gen(prompt, GROUNDED)[:220])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
