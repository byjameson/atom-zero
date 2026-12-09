"""Compare the repair-focused adapter with the beta-2.0 parent."""
from __future__ import annotations

import json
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
    update = load("authored_code_repair_objective.json")
    report = {
        "benchmark": "authored-code-24-v1",
        "objective": "repair-focused SFT from beta-2.0; 1411 repair rows with "
                     "the 24 holdout function names removed; 60 steps, "
                     "KL beta 2.0",
        "parent": parent,
        "repair_objective": update,
        "delta": update["passed"] - parent["passed"],
        "gate": {
            "requires": "repair objective > parent on authored tasks",
            "passed": update["passed"] > parent["passed"],
        },
        "caveat": "24 authored tasks; one task is a coarse delta. This checks "
                  "transfer of a repair objective, not a release claim.",
    }
    out = RESULTS / "authored_code_repair_delta.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
