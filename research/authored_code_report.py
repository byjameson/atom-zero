"""Compare beta-2.0 and update6 on the 24 authored code tasks."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def load(name: str) -> dict:
    data = json.loads((RESULTS / name).read_text(encoding="utf-8"))
    rows = data["results"]
    by_kind = {}
    for kind in ("implement", "repair"):
        selected = [row for row in rows if row["kind"] == kind]
        by_kind[kind] = {
            "passed": sum(bool(row["success"]) for row in selected),
            "total": len(selected),
        }
    return {
        "passed": sum(bool(row["success"]) for row in rows),
        "total": len(rows),
        "pass_rate": round(sum(bool(row["success"]) for row in rows)
                           / max(len(rows), 1), 3),
        "by_kind": by_kind,
        "failures": [row["name"] for row in rows if not row["success"]],
    }


def main() -> int:
    parent = load("authored_code_kl2.json")
    update = load("authored_code_update6.json")
    report = {
        "benchmark": "authored-code-24-v1",
        "parent": parent,
        "update6": update,
        "delta": update["passed"] - parent["passed"],
        "transfer_gate": {
            "requires": "update6 > parent on authored tasks",
            "passed": update["passed"] > parent["passed"],
        },
        "caveat": "24 authored tasks; one task is a coarse delta. Not a "
                  "release or ASI/RSI signal.",
    }
    out = RESULTS / "authored_code_delta.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
