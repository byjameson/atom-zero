"""Build a small HumanEval continual-learning SFT set (tasks 0-49).

The test verifier is the official HumanEval test, so the held-out 50-99 set is
independent of these training rows.
"""
from __future__ import annotations

import json
from pathlib import Path

from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "humaneval_continual" / "train.jsonl"


def main() -> int:
    rows = load_dataset("openai/openai_humaneval", split="test")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with OUT.open("w", encoding="utf-8") as handle:
        for row in rows.select(range(50)):
            entry = row["entry_point"]
            starter = row["prompt"].rstrip() + "\n    raise NotImplementedError\n"
            test_code = (row["test"].rstrip()
                         + f"\n\n\ndef test_solution():\n    check({entry})\n")
            user = (f"Fix this Python file so the tests pass. Return only the "
                    f"complete fixed file in one Python code block.\n\n"
                    f"File: solution.py\n{starter}\n\nTests:\n{test_code}\n\n"
                    f"Test failure:\nNotImplementedError")
            solution = row["prompt"].rstrip() + row["canonical_solution"]
            assistant = f"```python\n{solution}\n```"
            handle.write(json.dumps({"user": user, "assistant": assistant},
                                    ensure_ascii=False) + "\n")
            count += 1
    print("rows", count, "->", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
