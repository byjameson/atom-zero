"""Instruction benchmark, model-only vs the runtime format layer.

Runs the 70 held-out prompts through the model, then applies
``atomzero.format_router.route_format`` as the product path would. Reports both
rates so model capability and runtime behaviour stay separate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from atomzero.format_router import route_format
from research import instruction_eval, product_suite


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--out", default="research/results/instruction_routed.json")
    args = parser.parse_args()

    rows = [json.loads(line) for line in
            instruction_eval.DATA.open(encoding="utf-8") if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(args.checkpoint)
    model, tok = product_suite._load_checkpoint(
        args.checkpoint, device=args.device, tokenizer=tokenizer)

    model_pass = 0
    routed_pass = 0
    per_type: dict[str, dict] = {}
    for row in rows:
        prompt = product_suite.conversation_prompt(
            [{"role": "user", "content": row["prompt"]}])
        reply = product_suite.generate(model, tok, prompt, args.max_new).strip()
        routed = route_format(row["prompt"], reply)
        model_ok, _ = instruction_eval.check(row, reply)
        routed_ok, _ = instruction_eval.check(row, routed)
        model_pass += int(model_ok)
        routed_pass += int(routed_ok)
        stat = per_type.setdefault(row["type"], {"rows": 0, "model": 0, "routed": 0})
        stat["rows"] += 1
        stat["model"] += int(model_ok)
        stat["routed"] += int(routed_ok)
    for stat in per_type.values():
        stat["model_rate"] = round(stat["model"] / stat["rows"], 4)
        stat["routed_rate"] = round(stat["routed"] / stat["rows"], 4)

    summary = {"checkpoint": args.checkpoint, "rows": len(rows),
               "model_passed": model_pass,
               "model_rate": round(model_pass / len(rows), 4),
               "routed_passed": routed_pass,
               "routed_rate": round(routed_pass / len(rows), 4),
               "per_type": per_type, "content_free": True}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
