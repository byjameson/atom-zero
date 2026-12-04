"""Verified code-model portfolio from two-model controller eval runs.

Each run is a complete controller eval over the same tasks. The portfolio
succeeds on a task when any code model's patch passes the tests; the tests
decide, so the union is exactly what a sequential "try model A, then B" policy
would produce for deterministic models.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="append", required=True,
                        help="label=path/to/eval.json; repeatable")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    runs = {}
    for item in args.run:
        label, _, path = item.partition("=")
        if not path:
            raise SystemExit(f"bad --run {item!r}; expected label=path")
        runs[label] = json.loads(Path(path).read_text(encoding="utf-8"))

    report = {"runs": list(runs), "splits": {}}
    for split in ("fresh", "mbpp"):
        successes = {}
        for label, data in runs.items():
            successes[label] = {
                row["name"]: bool(row["success"])
                for row in data.get(split, [])
            }
        names = sorted(set().union(*[set(s) for s in successes.values()]))
        union = [n for n in names if any(s.get(n) for s in successes.values())]
        only = {
            label: [n for n in names
                    if successes[label].get(n)
                    and not any(s.get(n) for other, s in successes.items()
                                if other != label)]
            for label in successes
        }
        report["splits"][split] = {
            "tasks": len(names),
            "successes": {k: sum(v.values()) for k, v in successes.items()},
            "union_successes": len(union),
            "union_rate": len(union) / len(names) if names else 0.0,
            "union_tasks": union,
            "only_tasks": only,
        }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
