"""Build exact old-verified replay + verified self-generated HumanEval data."""
from __future__ import annotations

import json
import re
from pathlib import Path

from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[1]
SELFGEN = ROOT / "tmp" / "humaneval_selfgen"
OUT = ROOT / "data" / "continual_exact_replay_v1" / "train.jsonl"


def stub(signature: str, spec: str) -> str:
    return f'{signature}\n    """{spec}"""\n    raise NotImplementedError\n'


def mbpp_rows() -> list[dict]:
    rows = load_dataset("google-research-datasets/mbpp", "full",
                        split="test")
    out = []
    for row in rows.select(range(30)):  # task IDs 11-40
        match = re.search(r"def\s+(\w+)\s*\(", row.get("code", ""))
        if not match:
            continue
        name = match.group(1)
        signature = next(
            line.strip() for line in row["code"].splitlines()
            if line.strip().startswith("def "))
        spec = str(row.get("text") or "").strip()
        tests = "\n".join(f"    {line}" for line in row.get("test_list") or [])
        setup = str(row.get("test_setup_code") or "").strip()
        test_code = (f"from buggy import {name}\n{setup}\n\n"
                     f"def test_mbpp():\n{tests}\n")
        user = (f"Fix this Python file so the tests pass. Return only the "
                f"complete fixed file in one Python code block.\n\n"
                f"File: buggy.py\n{stub(signature, spec)}\n\n"
                f"Tests:\n{test_code}\n\nTest failure:\nNotImplementedError")
        out.append({"user": user,
                    "assistant": f"```python\n{row['code'].rstrip()}\n```",
                    "source": f"mbpp_replay_{row['task_id']}"})
    return out


def main() -> int:
    rows = load_dataset("openai/openai_humaneval", split="test")
    out = []
    for row in rows.select(range(20)):
        path = SELFGEN / f"{row['task_id'].replace('/', '_')}.py"
        if not path.is_file():
            continue
        entry = row["entry_point"]
        starter = row["prompt"].rstrip() + "\n    raise NotImplementedError\n"
        test_code = (row["test"].rstrip()
                     + f"\n\n\ndef test_solution():\n    check({entry})\n")
        user = (f"Fix this Python file so the tests pass. Return only the "
                f"complete fixed file in one Python code block.\n\n"
                f"File: solution.py\n{starter}\n\nTests:\n{test_code}\n\n"
                f"Test failure:\nNotImplementedError")
        out.append({"user": user,
                    "assistant": f"```python\n{path.read_text(encoding='utf-8').rstrip()}\n```",
                    "source": "humaneval_selfgen"})
    out += mbpp_rows()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as handle:
        for row in out:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("rows", len(out), "->", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
