"""Evaluate one command-per-turn format on the frozen v33 validation set."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)


def parse_command(text: str) -> str | None:
    match = FENCE.search(text)
    if not match:
        return None
    command = match.group(1).strip()
    parts = [part.strip() for part in text.split("```") if part.strip()]
    if len(parts) > 2:
        return None
    return command or None


def norm(text: str) -> str:
    return " ".join((text or "").split())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--data", default=str(
        ROOT / "data" / "terminal_tool_v33" / "validation.jsonl"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-new", type=int, default=192)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    import torch
    from peft import PeftModel
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    rows = [json.loads(line) for line in
            Path(args.data).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    if args.limit:
        rows = rows[:args.limit]
    tokenizer = AutoTokenizer.from_pretrained("byjameson/atom-zero-1.5b")
    base = AutoModelForCausalLM.from_pretrained(
        "byjameson/atom-zero-1.5b",
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True),
        device_map="auto")
    model = PeftModel.from_pretrained(base, args.adapter)
    model.eval()

    results = []
    fenced = 0
    exact = 0
    for row in rows:
        prompt = row["messages"][0]["content"]
        expected = parse_command(row["messages"][1]["content"]) or ""
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=args.max_new,
                                    do_sample=False,
                                    pad_token_id=tokenizer.eos_token_id)
        text = tokenizer.decode(output[0][inputs["input_ids"].shape[1]:],
                                skip_special_tokens=True)
        command = parse_command(text)
        ok_fence = command is not None
        ok_exact = ok_fence and norm(command) == norm(expected)
        fenced += int(ok_fence)
        exact += int(ok_exact)
        results.append({
            "expected": expected,
            "got": command,
            "raw": text[:500],
            "fenced": ok_fence,
            "exact": ok_exact,
        })
    payload = {
        "adapter": str(args.adapter),
        "total": len(results),
        "fenced": fenced,
        "exact": exact,
        "fence_rate": round(fenced / max(len(results), 1), 4),
        "exact_rate": round(exact / max(len(results), 1), 4),
        "results": results,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: payload[k] for k in
                      ("adapter", "total", "fenced", "exact",
                       "fence_rate", "exact_rate")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
