"""Filter repair_sft so it does not touch the 24 authored holdout tasks."""
from __future__ import annotations

import json
import re
from pathlib import Path

from research.authored_code_holdout import TASKS

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "repair_sft" / "train.jsonl"
OUT = ROOT / "data" / "repair_objective_v1" / "train.jsonl"

NAMES = {
    re.search(r"def\s+(\w+)\s*\(", task["starter"]).group(1)
    for task in TASKS
}


def main() -> int:
    rows = [json.loads(line) for line in
            SRC.read_text(encoding="utf-8").splitlines() if line.strip()]
    kept = []
    removed = 0
    for row in rows:
        match = re.search(r"def\s+(\w+)\s*\(", row.get("user", ""))
        if match and match.group(1) in NAMES:
            removed += 1
            continue
        kept.append(row)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        for row in kept:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"source_rows": len(rows), "kept": len(kept),
                      "removed_holdout_overlap": removed,
                      "out": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
