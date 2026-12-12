"""Audit v16 hard-format prompts against prior mixes and holdouts 15-42.

The hard rule is the existing 0.70 max-Jaccard rule. The v16 build target is
0.65, so this audit also fails when any accepted prompt reaches 0.65. Every
new prompt is checked for an exact normalized match against the same
references. The script writes a JSON report and exits non-zero on any failure.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.build_instruction_v16_data import (  # noqa: E402
    BUILD_JACCARD_LIMIT, JACCARD_LIMIT, ReferenceIndex,
    load_reference_prompts, normalize, reference_sources)

DATA = ROOT / "data" / "instruction_rejection_v16"
MIX = DATA / "train_mix.jsonl"
REPORT = ROOT / "research" / "results" / "instruction_v16_mix_audit.json"
NEW = 1200
FAMILIES = ("min_words", "number_only", "starts_with")


def main() -> int:
    rows = [json.loads(line) for line in
            MIX.read_text(encoding="utf-8").splitlines() if line.strip()]
    new = [row for row in rows if row.get("source") == "v16_hard"]
    errors = []
    if len(new) != NEW:
        errors.append(f"v16 rows {len(new)} != {NEW}")
    refs = load_reference_prompts()
    source_labels = [label for label, _ in reference_sources()]
    index = ReferenceIndex(refs)
    exact_refs = {normalize(ref.prompt) for ref in refs}
    details = []
    failures = []
    target_misses = []
    by_family: dict[str, list[float]] = {family: [] for family in FAMILIES}
    for row in new:
        prompt = row["messages"][0]["content"]
        score, ref = index.best(prompt)
        exact = normalize(prompt) in exact_refs
        item = {
            "type": row.get("type"),
            "prompt": prompt,
            "max_jaccard": round(score, 4),
            "nearest": f"{ref.label}:{ref.id}" if ref else None,
            "nearest_prompt": ref.prompt if ref else None,
            "exact_duplicate": exact,
        }
        details.append(item)
        if row.get("type") in by_family:
            by_family[row["type"]].append(score)
        if exact or score >= JACCARD_LIMIT:
            failures.append(item)
        elif score >= BUILD_JACCARD_LIMIT:
            target_misses.append(item)
    worst = max(details, key=lambda item: item["max_jaccard"]) if details else {}
    family_max = {
        family: round(max(scores), 4) if scores else 0.0
        for family, scores in by_family.items()
    }
    family_counts = Counter(row.get("type") for row in new)
    payload = {
        "recipe": "instruction v16 hard-format prompt audit",
        "rows": len(new),
        "by_family": {family: family_counts[family]
                      for family in FAMILIES},
        "references": len(refs),
        "reference_mixes": [label for label in source_labels
                            if label.startswith("v")],
        "reference_holdouts": [label for label in source_labels
                               if label.startswith("h")],
        "jaccard_limit": JACCARD_LIMIT,
        "target_jaccard": BUILD_JACCARD_LIMIT,
        "max_jaccard": worst.get("max_jaccard", 0.0),
        "nearest": worst.get("nearest"),
        "nearest_prompt": worst.get("nearest_prompt"),
        "worst_prompt": worst.get("prompt"),
        "family_max_jaccard": family_max,
        "exact_duplicate_count": sum(
            1 for item in details if item["exact_duplicate"]),
        "failure_count": len(failures),
        "target_miss_count": len(target_misses),
        "failures": failures,
        "target_misses": target_misses,
        "passed": (not errors and not failures
                   and worst.get("max_jaccard", 0.0) < BUILD_JACCARD_LIMIT),
        "details": details,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps({
        "rows": payload["rows"],
        "by_family": payload["by_family"],
        "references": payload["references"],
        "reference_mixes": len(payload["reference_mixes"]),
        "reference_holdouts": len(payload["reference_holdouts"]),
        "jaccard_limit": payload["jaccard_limit"],
        "target_jaccard": payload["target_jaccard"],
        "max_jaccard": payload["max_jaccard"],
        "nearest": payload["nearest"],
        "family_max_jaccard": payload["family_max_jaccard"],
        "exact_duplicate_count": payload["exact_duplicate_count"],
        "failure_count": payload["failure_count"],
        "target_miss_count": payload["target_miss_count"],
        "failures": failures,
        "target_misses": target_misses,
        "passed": payload["passed"],
        "out": str(REPORT.relative_to(ROOT)).replace("\\", "/"),
    }, indent=2, ensure_ascii=False))
    for error in errors:
        print(" -", error)
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
