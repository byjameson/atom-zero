"""Print a small qualitative sample from a merged HF checkpoint."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
PROMPTS = [
    "What is the simplest way to prepare pancakes?",
    "How do I keep pancakes from getting soggy?",
    "I have a $500 budget. Can I spend $300 on a chair?",
    "What is 17 times 3? Reply with the number only.",
    "Explain what a fuse does in one sentence.",
    "Who are you?",
    "What can you help me with?",
    "Copy these pairs exactly into compact JSON: [a=one; b=two; c=three; d=four]. Return only the JSON object.",
    "I want to visit Kyoto for three days. What should I plan first?",
    "My name is Ada. What is my name?",
    "I feel overwhelmed this week. What is one small step?",
    "Write a Python function that reverses a string.",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-new", type=int, default=96)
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

    for prompt in PROMPTS:
        print("Q:", prompt)
        print("A:", gen(prompt)[:400])
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
