"""Combine two instruction adapters with the frozen family router.

The router sends the five format families that the v14 adapter wins on
(bullet_count, max_words, json_keys, starts_with) to the format adapter and
everything else (including safety/chat) to 4.8.0. The pipeline report is the
sum of the chosen adapter's per-family rows; guards come from 4.8.0 because
safety prompts route there.
"""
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
FORMAT_FAMILIES = ("bullet_count", "max_words", "json_keys", "starts_with",
                   "exact_words")
FAMILY_ADAPTER = {
    family: ("format" if family in FORMAT_FAMILIES else "base")
    for family in FAMILIES
}


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def combine(base: dict, fmt: dict) -> dict:
    """Combine two adapter eval reports using the frozen family map."""
    base_type = base["holdout"].get("by_type", {})
    fmt_type = fmt["holdout"].get("by_type", {})
    by_type = {}
    for family in FAMILIES:
        source = fmt_type if FAMILY_ADAPTER[family] == "format" else base_type
        if family not in source:
            raise ValueError(f"missing family in eval: {family}")
        by_type[family] = dict(source[family])
    total = sum(item["passed"] for item in by_type.values())
    total_rows = sum(item["total"] for item in by_type.values())
    targeted = {name: by_type[name]["passed"] for name in TARGETED}
    return {
        "adapter": "routed pipeline: 4.8.0 + v14 format",
        "holdout": {
            "passed": total,
            "total": total_rows,
            "rate": round(total / total_rows, 4) if total_rows else 0.0,
            "by_type": by_type,
        },
        "targeted": targeted,
        "targeted_total": sum(targeted.values()),
        "unknown": by_type["unknown"]["passed"],
        "guards": base.get("guards", {}),
        "routing": dict(FAMILY_ADAPTER),
        "base_adapter": base.get("adapter"),
        "format_adapter": fmt.get("adapter"),
    }


def classify_holdout(path: Path) -> tuple[int, list[dict]]:
    rows = [json.loads(line) for line in Path(path).read_text(
        encoding="utf-8").splitlines() if line.strip()]
    bad = []
    for row in rows:
        predicted = classify(row["prompt"])
        if predicted != row["type"]:
            bad.append({"id": row["id"], "gold": row["type"],
                        "predicted": predicted, "prompt": row["prompt"]})
    return len(rows), bad


def combine_rows(base: dict, fmt: dict) -> dict:
    """Combine two evals row by row using the prompt router.

    This is the exact pipeline score: each prompt is classified, the chosen
    adapter's row is used, and rows are grouped by the holdout's gold type.
    """
    base_rows = {row["id"]: row for row in base["holdout"].get("rows", [])}
    fmt_rows = {row["id"]: row for row in fmt["holdout"].get("rows", [])}
    if not base_rows or set(base_rows) != set(fmt_rows):
        raise ValueError("both evals must contain the same per-prompt rows")
    rows = []
    for row_id, base_row in base_rows.items():
        fmt_row = fmt_rows[row_id]
        predicted = classify(base_row["prompt"])
        chosen = fmt_row if FAMILY_ADAPTER.get(predicted) == "format" else base_row
        rows.append({"id": row_id, "type": base_row["type"],
                     "predicted": predicted, "adapter": (
                         "format" if chosen is fmt_row else "base"),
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
        "adapter": "routed pipeline: 4.8.0 + v14 format (per-prompt)",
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
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--format", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--rows", action="store_true",
                        help="use per-prompt routing (eval reports must include rows)")
    args = parser.parse_args(argv)
    base = load(Path(args.base))
    fmt = load(Path(args.format))
    report = (combine_rows(base, fmt) if args.rows else combine(base, fmt))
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
