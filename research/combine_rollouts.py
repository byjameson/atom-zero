"""Union two terminal rollout transcript sets (portfolio selection by pytest)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcripts", nargs="+", required=True)
    parser.add_argument("--labels", nargs="+", default=None)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    labels = args.labels or [f"member{i + 1}"
                             for i in range(len(args.transcripts))]
    if len(labels) != len(args.transcripts):
        raise SystemExit("labels and transcripts differ in length")
    sets = {label: {row["task"]: row for row in read_rows(Path(path))}
            for label, path in zip(labels, args.transcripts)}
    tasks = sorted(next(iter(sets.values())).keys())
    for label, mapping in sets.items():
        if sorted(mapping) != tasks:
            raise SystemExit(f"{label}: task set mismatch")

    rows = []
    for task in tasks:
        member_status = {label: {
            "status": sets[label][task]["status"],
            "tests_passed": bool(sets[label][task]["tests_passed"]),
            "marker_seen": bool(sets[label][task]["marker_seen"]),
            "turns": sets[label][task]["turns_used"],
        } for label in sets}
        passing = [label for label, value in member_status.items()
                   if value["tests_passed"]]
        marked = [label for label, value in member_status.items()
                  if value["status"] == "passed"]
        rows.append({
            "task": task,
            "members": member_status,
            "any_tests_passed": bool(passing),
            "any_marked_pass": bool(marked),
            "first_passing_member": passing[0] if passing else None,
        })
    payload = {
        "members": labels,
        "tasks": len(tasks),
        "union_tests_passed": sum(1 for row in rows
                                  if row["any_tests_passed"]),
        "union_marked_pass": sum(1 for row in rows if row["any_marked_pass"]),
        "rows": rows,
    }
    Path(args.out).write_text(json.dumps(payload, indent=2,
                                        ensure_ascii=False) + "\n",
                              encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("members", "tasks", "union_tests_passed",
                       "union_marked_pass")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
