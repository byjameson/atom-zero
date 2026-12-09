"""Build replay + verified self-generated continual-learning data."""
from __future__ import annotations

import json
from pathlib import Path

from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[1]
SELFGEN = ROOT / "tmp" / "humaneval_selfgen"
OUT = ROOT / "data" / "continual_replay_v1" / "train.jsonl"


def main() -> int:
    rows = load_dataset("openai/openai_humaneval", split="test")
    seen = 0
    out = []
    for row in rows.select(range(20)):
        code_path = SELFGEN / f"{row['task_id'].replace('/', '_')}.py"
        if not code_path.is_file():
            continue
        entry = row["entry_point"]
        starter = row["prompt"].rstrip() + "\n    raise NotImplementedError\n"
        test_code = (row["test"].rstrip()
                     + f"\n\n\ndef test_solution():\n    check({entry})\n")
        user = (f"Fix this Python file so the tests pass. Return only the "
                f"complete fixed file in one Python code block.\n\n"
                f"File: solution.py\n{starter}\n\nTests:\n{test_code}\n\n"
                f"Test failure:\nNotImplementedError")
        solution = code_path.read_text(encoding="utf-8").rstrip()
        out.append({"user": user,
                    "assistant": f"```python\n{solution}\n```",
                    "source": "humaneval_selfgen"})
        seen += 1

    replay = []
    with (ROOT / "tmp" / "kaggle_v2_dataset" / "train.jsonl").open(
            encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if str(row.get("task", "")).startswith("mbpp_"):
                replay.append({"user": row["user"],
                               "assistant": row["assistant"],
                               "source": "mbpp_replay"})
            if len(replay) >= 60:
                break
    out += replay
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as handle:
        for row in out:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("selfgen", seen, "replay", len(replay), "total", len(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
