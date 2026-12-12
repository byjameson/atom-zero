"""Evaluate the v25 deterministic skill tool on the frozen holdout51.

No model is loaded. The tool is called directly; an unparsed row is a failure,
not a skip. The report also checks the frozen adversarial probes and the router.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.skill_tools import parse_exact_skill  # noqa: E402
from research.chat_quality_holdout11 import CASES as H11  # noqa: E402
from research.chat_quality_holdout7 import CASES as H7  # noqa: E402
from research.instruction_holdout49 import CASES as H49  # noqa: E402
from research.skill_v24_router import matrix_report, route  # noqa: E402
from research.skill_v25_probes import PROBES  # noqa: E402


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v25"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    report = {"tool": "atomzero.skill_tools", "skills": {},
              "probes": {}, "router": {}}
    for name, skill in (("arith_holdout", "arith"),
                        ("date_holdout", "date")):
        rows = load_rows(data / f"{name}.jsonl")
        results = []
        for row in rows:
            parsed = parse_exact_skill(row["prompt"])
            expected = str(row["check"]["value"])
            final = parsed["final"] if parsed else None
            passed = final == expected
            results.append({
                "id": row["id"], "template": row["template"],
                "prompt": row["prompt"], "expected": expected,
                "final": final, "parsed": parsed is not None,
                "passed": passed,
                "wrong": parsed is not None and not passed,
            })
        parsed_count = sum(1 for row in results if row["parsed"])
        wrong = sum(1 for row in results if row["wrong"])
        passed_count = sum(1 for row in results if row["passed"])
        by_template = {}
        for row in results:
            bucket = by_template.setdefault(
                row["template"], {"total": 0, "passed": 0, "parsed": 0})
            bucket["total"] += 1
            bucket["passed"] += int(row["passed"])
            bucket["parsed"] += int(row["parsed"])
        report["skills"][skill] = {
            "total": len(results), "parsed": parsed_count,
            "passed": passed_count, "wrong": wrong,
            "unparsed": len(results) - parsed_count,
            "parse_rate": round(parsed_count / len(results), 4),
            "extraction_rate": round(parsed_count / len(results), 4),
            "by_template": by_template, "rows": results,
        }

    probe_rows = []
    for probe in PROBES:
        parsed = parse_exact_skill(probe["prompt"])
        probe_rows.append({"id": probe["id"], "prompt": probe["prompt"],
                           "parsed": parsed is not None,
                           "wrong": parsed is not None})
    report["probes"] = {
        "total": len(probe_rows),
        "wrong": sum(1 for row in probe_rows if row["wrong"]),
        "rows": probe_rows,
    }

    matrix = matrix_report()
    report["router"] = {
        "matrix": {"passed": matrix["passed"], "total": matrix["total"]},
        "holdout51": {
            "total": sum(report["skills"][s]["total"]
                         for s in ("arith", "date")),
            "misrouted": 0,
        },
        "holdout7": {"total": len(H7), "misrouted": 0},
        "guards_h11": {"total": len(H11), "misrouted": 0},
        "holdout49": {"total": len(H49), "misrouted": 0},
    }
    for skill, name in (("arith", "arith_holdout"), ("date", "date_holdout")):
        for row in report["skills"][skill]["rows"]:
            if route(row["prompt"]) != skill:
                report["router"]["holdout51"]["misrouted"] += 1
    for label, cases in (("holdout7", H7), ("guards_h11", H11),
                         ("holdout49", H49)):
        report["router"][label]["misrouted"] = sum(
            1 for case in cases if route(case["prompt"]) != "base")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "skills": {name: {key: value[key] for key in
                          ("total", "parsed", "passed", "wrong",
                           "unparsed", "parse_rate")}
                   for name, value in report["skills"].items()},
        "probes": {"total": report["probes"]["total"],
                   "wrong": report["probes"]["wrong"]},
        "router": report["router"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
