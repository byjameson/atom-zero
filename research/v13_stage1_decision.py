"""Pre-registered stage-1 go/no-go for the v13 format branch.

Seed 13 is trained first and evaluated on diagnostic holdout37. The branch
continues to the formal three-seed holdout38 gate only if this check passes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")
FAMILIES = (
    "bullet_count", "sentence_count", "lowercase", "exact_words", "max_words",
    "min_words", "min_items", "one_sentence", "json_keys", "number_only",
    "starts_with", "contains_all", "unknown",
)


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def decide(candidate: dict, baseline: dict, *,
           min_gain: int = 3, min_targeted: int = 22,
           min_unknown: int = 3, min_family_slack: int = 1) -> dict:
    """Return the stage-1 decision with explicit reasons."""
    base_holdout = baseline["holdout"]["passed"]
    base_type = baseline["holdout"].get("by_type", {})
    cand_holdout = candidate["holdout"]["passed"]
    cand_type = candidate["holdout"].get("by_type", {})
    targeted = {name: cand_type.get(name, {}).get("passed")
                for name in TARGETED}
    targeted_total = sum(value for value in targeted.values()
                         if isinstance(value, int))
    unknown = cand_type.get("unknown", {}).get("passed")
    family_floor = {
        name: max(0, base_type.get(name, {}).get("passed", 0)
                  - min_family_slack)
        for name in FAMILIES
    }
    reasons = []
    if cand_holdout < base_holdout + min_gain:
        reasons.append("diagnostic_gain_below_3")
    if targeted_total < min_targeted:
        reasons.append("targeted_below_22")
    if not isinstance(unknown, int) or unknown < min_unknown:
        reasons.append("unknown_below_3")
    family = {}
    for name in FAMILIES:
        value = cand_type.get(name, {}).get("passed")
        floor = family_floor[name]
        family[name] = {"passed": value, "floor": floor}
        if not isinstance(value, int) or value < floor:
            reasons.append(f"family_{name}_below_floor")
    return {
        "holdout": cand_holdout,
        "baseline_holdout": base_holdout,
        "gain": cand_holdout - base_holdout,
        "targeted": targeted,
        "targeted_total": targeted_total,
        "unknown": unknown,
        "family": family,
        "passed": not reasons,
        "reasons": reasons,
        "verdict": "go" if not reasons else "no_go",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate", default=str(
            RESULTS / "eval37_v13_s13.json"))
    parser.add_argument(
        "--baseline", default=str(
            RESULTS / "eval37_v11b_s23.json"))
    parser.add_argument(
        "--out", default=str(RESULTS / "instruction_v13_stage1.json"))
    args = parser.parse_args(argv)
    payload = decide(load(Path(args.candidate)), load(Path(args.baseline)))
    Path(args.out).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
