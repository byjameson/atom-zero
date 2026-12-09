"""Combine JSON repair pairs with canonical rows for the repair objective."""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "json_repair_objective_v1" / "train.jsonl"
SOURCES = [
    ROOT / "data" / "json_family_repair_v1" / "train.jsonl",
    ROOT / "data" / "json_family_train1" / "train.jsonl",
    ROOT / "data" / "json_family_train2" / "train.jsonl",
]


def main() -> int:
    rows = []
    for path in SOURCES:
        rows.extend(json.loads(line) for line in
                    path.read_text(encoding="utf-8").splitlines()
                    if line.strip())
    random.Random(137).shuffle(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"rows": len(rows), "out": str(OUT),
                      "sources": [str(p) for p in SOURCES]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
