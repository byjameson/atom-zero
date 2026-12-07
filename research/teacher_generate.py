"""Generate verifier-filterable code samples from a code-specialized teacher.

The teacher is an HF chat model (e.g. Qwen2.5-Coder). For every row in a
user/assistant JSONL it generates ``--samples`` completions; the VM test
runner (``research/run_mbpp_tests.py``) keeps the ones that pass. The filtered
rows become distillation SFT data for Atom Zero.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen2.5-Coder-1.5B-Instruct")
    parser.add_argument("--data", default="data/mbpp_code_sft/train.jsonl")
    parser.add_argument("--out", default="tmp/teacher_samples.json")
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--max-new", type=int, default=512)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args(argv)

    tokenizer = AutoTokenizer.from_pretrained(
        args.model, trust_remote_code=True)
    dtype = torch.float16 if args.device != "cpu" else torch.float32
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=dtype, low_cpu_mem_usage=True,
        trust_remote_code=True).to(args.device).eval()

    rows = [json.loads(line) for line in
            (ROOT / args.data).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    if args.limit:
        rows = rows[: args.limit]
    records = []
    for index, row in enumerate(rows):
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": row["user"]}],
            tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt").to(args.device)
        for sample in range(args.samples):
            with torch.inference_mode():
                output = model.generate(
                    **inputs, max_new_tokens=args.max_new,
                    do_sample=True, temperature=args.temperature,
                    top_p=0.95, pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(
                output[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)
            records.append({"task": row.get("task"), "sample": sample,
                            "generated": text})
        if (index + 1) % 20 == 0:
            print("rows", index + 1, "samples", len(records), flush=True)

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model": args.model, "max_new": args.max_new,
                               "records": records}, indent=1,
                              ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print("wrote", len(records), out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
