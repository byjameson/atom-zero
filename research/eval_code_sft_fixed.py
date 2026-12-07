"""Evaluate a dense code checkpoint with a fixed generation budget.

``compare_adapters.exact_match_metrics`` caps each row at the reference
answer length + 4 tokens, which truncates verbose generations mid-function.
This script always generates up to ``--max-new`` tokens, then reports:

- normalized exact match (same comparison as the trainer);
- ``compile_ok``: the generated answer parses as Python;
- ``def_ok``: the expected function name appears in the generated code.

It is a diagnostic, not a capability gate.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import time
from pathlib import Path

from research.adapter_runtime import load_model
from research.compare_adapters import (
    _default_generator,
    answers_match,
    generation_prompt,
)

ROOT = Path(__file__).resolve().parents[1]
DEF = re.compile(r"def\s+(\w+)\s*\(")


def expected_function(answer: str) -> str:
    match = DEF.search(answer or "")
    return match.group(1) if match else ""


def code_of(text: str) -> str:
    fences = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL)
    return max(fences, key=len).strip() if fences else (text or "").strip()


def read_jsonl(path: Path) -> list[dict]:
    """Read user/assistant rows without dropping labels such as ``task``."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if isinstance(row, dict) and row.get("user") and row.get("assistant"):
            rows.append(row)
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data", default="data/mbpp_code_sft/eval.jsonl")
    parser.add_argument("--tokenizer", default="data/chat_en_bpe8k.json")
    parser.add_argument("--max-new", type=int, default=512)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", default="tmp/code_sft_fixed_eval.json")
    args = parser.parse_args(argv)

    rows = read_jsonl(ROOT / args.data)
    if args.limit:
        rows = rows[: args.limit]
    model, tok = load_model(
        args.checkpoint, tokenizer=str(ROOT / args.tokenizer),
        device=args.device)

    records = []
    matches = compile_ok = def_ok = 0
    started = time.time()
    for row in rows:
        prompt = generation_prompt(row)
        text = _default_generator(model, tok, prompt, args.max_new)
        code = code_of(text)
        matched = answers_match(row.get("assistant", ""), text)
        try:
            ast.parse(code)
            compiled = True
        except SyntaxError:
            compiled = False
        want = expected_function(row.get("assistant", ""))
        has_def = bool(want and re.search(rf"def\s+{re.escape(want)}\s*\(", code))
        matches += int(matched)
        compile_ok += int(compiled)
        def_ok += int(bool(has_def))
        records.append({
            "task": row.get("task"),
            "match": matched,
            "compile_ok": compiled,
            "def_ok": bool(has_def),
            "generated": text,
        })

    payload = {
        "checkpoint": str(args.checkpoint),
        "data": str(args.data),
        "examples": len(rows),
        "max_new": args.max_new,
        "exact_match": matches,
        "compile_ok": compile_ok,
        "def_ok": def_ok,
        "elapsed_seconds": round(time.time() - started, 1),
        "records": records,
    }
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(f"examples {len(rows)} exact {matches} compile {compile_ok} "
          f"def {def_ok} max_new {args.max_new} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
