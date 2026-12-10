"""Teacher distillation for instruction v8 (targeted constraint prompts).

Uses Qwen/Qwen2.5-1.5B-Instruct. Candidates are kept only if they satisfy the
exact-rule checker for their family.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import (  # noqa: E402
    UNKNOWN_MARKERS_V2, check_reply)

DATA = ROOT / "data" / "instruction_rejection_v8"
PROMPTS = DATA / "prompts.jsonl"
OUT = DATA / "teacher_accepted.jsonl"
MANIFEST = DATA / "teacher_manifest.json"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--samples", type=int, default=6)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--max-new", type=int, default=96)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--seed", type=int, default=211)
    parser.add_argument("--prompts", default=str(PROMPTS))
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--manifest", default=str(MANIFEST))
    args = parser.parse_args(argv)

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = [json.loads(line) for line in Path(args.prompts).open(
        encoding="utf-8") if line.strip()]
    if args.limit:
        rows = rows[:args.limit]
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.float16).to(args.device).eval()
    torch.manual_seed(args.seed)
    accepted = []
    stats = {}
    for index, row in enumerate(rows, 1):
        inputs = tokenizer.apply_chat_template(
            [{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True, return_tensors="pt",
            return_dict=True).to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=args.max_new, do_sample=True,
                temperature=args.temperature, top_p=args.top_p,
                num_return_sequences=args.samples,
                pad_token_id=tokenizer.eos_token_id)
        seen = set()
        kept = 0
        for j in range(output.shape[0]):
            answer = tokenizer.decode(
                output[j][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True).strip()
            if not answer or answer in seen:
                continue
            seen.add(answer)
            ok, _ = check_reply(row, answer, UNKNOWN_MARKERS_V2)
            if not ok:
                continue
            accepted.append({
                "messages": [
                    {"role": "user", "content": row["prompt"]},
                    {"role": "assistant", "content": answer},
                ],
                "type": row["type"],
                "source": "qwen2.5-1.5b-instruct-v8",
                "sample": j,
            })
            kept += 1
        stat = stats.setdefault(row["type"], {"prompts": 0, "accepted": 0})
        stat["prompts"] += 1
        stat["accepted"] += kept
        if index % 10 == 0 or index == len(rows):
            print(index, row["id"], row["type"], "kept", kept, flush=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n"
                for item in accepted),
        encoding="utf-8", newline="\n")
    manifest = {
        "recipe": "teacher distillation v8 targeted constraints",
        "teacher": args.model,
        "prompts": len(rows),
        "samples_per_prompt": args.samples,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_new": args.max_new,
        "accepted": len(accepted),
        "by_type": stats,
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }
    Path(args.manifest).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
