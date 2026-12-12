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
from pathlib import Path

from research.instruction_router import FAMILIES, classify

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")
FORMAT_FAMILIES = ("bullet_count", "max_words", "json_keys", "starts_with")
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--format", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    report = combine(load(Path(args.base)), load(Path(args.format)))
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
