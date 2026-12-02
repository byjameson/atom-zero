"""Build a tiny coding-SFT set from the verified agent-loop train tasks."""
from __future__ import annotations

import json
from pathlib import Path

from research import agent_loop_suite

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/agent_code_sft/train.jsonl"
REPEAT = 10


def prompt_for(name: str, buggy: str) -> str:
    return (
        "<|user|> Fix this Python file so the tests pass. Return only the "
        "complete fixed file in one Python code block.\n\n"
        f"File: buggy.py\n{buggy}\n\n"
        "Test failure:\nnone\n<|assistant|>")


def main() -> int:
    rows = []
    for task in agent_loop_suite._tasks():
        buggy = (task.directory / "buggy.py").read_text(encoding="utf-8")
        fixed = agent_loop_suite.FIXES[task.name]
        row = {"user": prompt_for(task.name, buggy), "assistant": fixed,
               "task": task.name}
        rows.extend(dict(row) for _ in range(REPEAT))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                           for row in rows), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "out": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
