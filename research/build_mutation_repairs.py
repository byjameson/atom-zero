"""Build buggy variants of MBPP train rows for repair SFT.

The model was trained with ``Test failure: none`` and never saw a real test
error, while the controller shows the last failure on every retry. This
builder mutates canonical solutions into compiling-but-wrong variants; the VM
runner executes them, captures the real failure, and emits
``(buggy + tests + failure) -> canonical`` rows.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUM = re.compile(r"(?<![\w.])(\d+)(?![\w.])")


def mutations(code: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    m = NUM.search(code)
    if m:
        value = int(m.group(1))
        out.append(("off_by_one",
                    code[:m.start()] + str(value + 1) + code[m.end():]))
    if "==" in code:
        out.append(("flip_compare", code.replace("==", "!=", 1)))
    if " + " in code:
        out.append(("swap_plus", code.replace(" + ", " - ", 1)))
    returns = list(re.finditer(r"return\s+([^\n]+)", code))
    if returns:
        match = returns[-1]
        out.append(("return_none",
                    code[:match.start()] + "return None" + code[match.end():]))
    lines = code.splitlines()
    candidates = [i for i, line in enumerate(lines)
                  if line.strip() and not line.lstrip().startswith(("def ", "return", "#"))]
    if candidates:
        drop = candidates[len(candidates) // 2]
        out.append(("drop_line", "\n".join(lines[:drop] + lines[drop + 1:])))
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", default="data/mbpp_code_sft/train.jsonl")
    parser.add_argument("--tests", default="data/mbpp_code_sft/tests.json")
    parser.add_argument("--out", default="tmp/repair_bundle.json")
    parser.add_argument("--per-task", type=int, default=2)
    parser.add_argument("--seed", type=int, default=13)
    args = parser.parse_args(argv)

    rows = [json.loads(line) for line in
            (ROOT / args.train).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    tests = json.loads((ROOT / args.tests).read_text(encoding="utf-8"))
    rng = random.Random(args.seed)
    bundle = []
    for row in rows:
        task = str(row.get("task") or "")
        tid = re.search(r"(\d+)$", task)
        code = str(row.get("assistant") or "")
        if not tid or tid.group(1) not in tests or not code.strip():
            continue
        chosen = []
        candidates = mutations(code)
        rng.shuffle(candidates)
        for name, buggy in candidates:
            try:
                compile(buggy, "<buggy>", "exec")
            except SyntaxError:
                continue
            if buggy == code:
                continue
            chosen.append({"task": task, "mutation": name, "buggy": buggy,
                           "canonical": code, "tests": tests[tid.group(1)]})
            if len(chosen) >= args.per_task:
                break
        bundle.extend(chosen)

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print("bundle", len(bundle), out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
