"""Build distillation SFT rows from verifier-passing teacher samples.

Inputs:
- teacher generations JSON (``research/teacher_generate.py``);
- VM test results JSON (``research/run_mbpp_tests.py``) on those generations;
- the original user/assistant JSONL (for the prompt and task id).

Only samples whose tests pass are kept; the assistant target is the teacher's
extracted code.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def code_of(text: str) -> str:
    fences = FENCE.findall(text or "")
    return max(fences, key=len).strip() if fences else (text or "").strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generations", required=True)
    parser.add_argument("--tests", required=True)
    parser.add_argument("--data", default="data/mbpp_code_sft/train.jsonl")
    parser.add_argument("--out", default="data/distill_sft/train.jsonl")
    args = parser.parse_args(argv)

    generated = json.loads(
        (ROOT / args.generations).read_text(encoding="utf-8"))["records"]
    tested = json.loads(
        (ROOT / args.tests).read_text(encoding="utf-8"))["rows"]
    originals = {}
    for line in (ROOT / args.data).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            originals[str(row.get("task"))] = row

    rows = []
    for sample, result in zip(generated, tested):
        if result.get("status") != "pass":
            continue
        source = originals.get(str(sample.get("task")))
        if not source:
            continue
        code = code_of(str(sample.get("generated") or ""))
        if not code:
            continue
        rows.append({"user": source["user"], "assistant": code,
                     "task": sample.get("task"), "teacher": "code_model"})

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
                   + "\n", encoding="utf-8")
    print("distill rows", len(rows), "from", len(generated), "samples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
