"""Build the two pre-registered JSON-family update sets."""
from __future__ import annotations

import json
from pathlib import Path

from research.authored_json_family import TASKS

ROOT = Path(__file__).resolve().parents[1]


def prompt_for(task: dict) -> str:
    return (
        "Fix this Python file so the tests pass. Return only the complete "
        "fixed file in one Python code block.\n\n"
        f"File: solution.py\n{task['starter']}\n\n"
        f"Tests:\nfrom solution import *\n\n{task['tests']}\n\n"
        f"Test failure:\n{task['failure']}"
    )


def main() -> int:
    for split in ("train1", "train2"):
        rows = []
        for task in TASKS:
            if task["split"] != split:
                continue
            rows.append({
                "user": prompt_for(task),
                "assistant": f"```python\n{task['solution'].rstrip()}\n```",
                "source": f"json_family_{split}",
            })
        out = ROOT / "data" / f"json_family_{split}" / "train.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(split, len(rows), "->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
