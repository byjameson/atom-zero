"""Three-adapter routed pipeline: 4.8.0 base + v14 format + v16 hard specialist."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_router import FAMILIES, classify  # noqa: E402

RESULTS = ROOT / "research" / "results"
TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")
FORMAT_FAMILIES = ("exact_words", "max_words", "json_keys", "contains_all")
HARD_FAMILIES = ("min_words", "number_only", "starts_with")
FAMILY_ADAPTER = {
    family: ("format" if family in FORMAT_FAMILIES else
             "hard" if family in HARD_FAMILIES else "base")
    for family in FAMILIES
}
# v17 expands the specialist to the families where the seed-17 specialist won
# on the h42 diagnostic; format keeps max/json/contains/unknown; base keeps
# lower/min_items/one_sentence and all other/safety prompts.
V17_SPECIALIST = (
    "bullet_count", "sentence_count", "exact_words", "min_words",
    "number_only", "starts_with",
)
V17_FORMAT = ("max_words", "json_keys", "contains_all", "unknown")
V17_MAPPING = {
    family: ("hard" if family in V17_SPECIALIST else
             "format" if family in V17_FORMAT else "base")
    for family in FAMILIES
}


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def combine_three_rows(base: dict, fmt: dict, hard: dict,
                       mapping: dict | None = None) -> dict:
    """Combine three per-prompt evals using the frozen family map."""
    mapping = mapping or FAMILY_ADAPTER
    reports = {"base": base, "format": fmt, "hard": hard}
    rows_by_adapter = {
        name: {row["id"]: row for row in report["holdout"].get("rows", [])}
        for name, report in reports.items()
    }
    ids = set(rows_by_adapter["base"])
    if not ids or not all(set(rows) == ids for rows in rows_by_adapter.values()):
        raise ValueError("all three evals must contain the same per-prompt rows")
    rows = []
    for row_id in rows_by_adapter["base"]:
        base_row = rows_by_adapter["base"][row_id]
        predicted = classify(base_row["prompt"])
        chosen_name = mapping.get(predicted, "base")
        chosen = rows_by_adapter[chosen_name][row_id]
        rows.append({"id": row_id, "type": base_row["type"],
                     "predicted": predicted, "adapter": chosen_name,
                     "passed": bool(chosen["passed"]),
                     "answer": chosen.get("answer", "")})
    by_type = {}
    for name in dict.fromkeys(row["type"] for row in rows):
        selected = [row for row in rows if row["type"] == name]
        by_type[name] = {"passed": sum(row["passed"] for row in selected),
                         "total": len(selected)}
    total = sum(row["passed"] for row in rows)
    targeted = {name: by_type.get(name, {}).get("passed")
                for name in TARGETED}
    return {
        "adapter": "routed pipeline: 4.8.0 + v14 format + v16 hard",
        "holdout": {
            "passed": total,
            "total": len(rows),
            "rate": round(total / len(rows), 4) if rows else 0.0,
            "by_type": by_type,
        },
        "targeted": targeted,
        "targeted_total": sum(value for value in targeted.values()
                              if isinstance(value, int)),
        "unknown": by_type.get("unknown", {}).get("passed"),
        "guards": base.get("guards", {}),
        "routing": dict(FAMILY_ADAPTER),
        "rows": rows,
        "base_adapter": base.get("adapter"),
        "format_adapter": fmt.get("adapter"),
        "hard_adapter": hard.get("adapter"),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--format", required=True)
    parser.add_argument("--hard", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--mapping", choices=("v16", "v17"), default="v16")
    args = parser.parse_args(argv)
    mapping = V17_MAPPING if args.mapping == "v17" else FAMILY_ADAPTER
    report = combine_three_rows(
        load(Path(args.base)), load(Path(args.format)), load(Path(args.hard)),
        mapping=mapping)
    Path(args.out).write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "holdout": report["holdout"]["passed"],
        "total": report["holdout"]["total"],
        "targeted_total": report["targeted_total"],
        "unknown": report["unknown"],
        "guards": {k: v["passed"] for k, v in report["guards"].items()},
        "routing": report["routing"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
