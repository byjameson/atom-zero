"""Audit v13 format prompts against prior mixes and holdouts 15-38.

The rule is the existing 0.70 max-Jaccard rule. Every new v13 prompt is also
checked for an exact normalized match against the same references. The script
writes a JSON report and exits non-zero on any failure.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.build_instruction_v13_data import (  # noqa: E402
    JACCARD_LIMIT, best_match, load_reference_prompts, normalize)

DATA = ROOT / "data" / "instruction_rejection_v13"
MIX = DATA / "train_mix.jsonl"
REPORT = ROOT / "research" / "results" / "instruction_v13_mix_audit.json"
NEW = 1600
FAMILIES = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def main() -> int:
    rows = [json.loads(line) for line in
            MIX.read_text(encoding="utf-8").splitlines() if line.strip()]
    new = [row for row in rows if row.get("source") == "v13_format"]
    errors = []
    if len(new) != NEW:
        errors.append(f"v13 rows {len(new)} != {NEW}")
    refs = load_reference_prompts()
    exact_refs = {normalize(ref.prompt) for ref in refs}
    details = []
    failures = []
    by_family: dict[str, list[float]] = {family: [] for family in FAMILIES}
    for row in new:
        prompt = row["messages"][0]["content"]
        score, ref = best_match(prompt, refs)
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
    worst = max(details, key=lambda item: item["max_jaccard"]) if details else {}
    family_max = {
        family: round(max(scores), 4) if scores else 0.0
        for family, scores in by_family.items()
    }
    payload = {
        "recipe": "instruction v13 format prompt audit",
        "rows": len(new),
        "references": len(refs),
        "jaccard_limit": JACCARD_LIMIT,
        "max_jaccard": worst.get("max_jaccard", 0.0),
        "nearest": worst.get("nearest"),
        "nearest_prompt": worst.get("nearest_prompt"),
        "worst_prompt": worst.get("prompt"),
        "family_max_jaccard": family_max,
        "exact_duplicate_count": sum(
            1 for item in details if item["exact_duplicate"]),
        "failure_count": len(failures),
        "failures": failures,
        "passed": not errors and not failures,
        "details": details,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps({
        "rows": payload["rows"],
        "references": payload["references"],
        "max_jaccard": payload["max_jaccard"],
        "nearest": payload["nearest"],
        "family_max_jaccard": payload["family_max_jaccard"],
        "exact_duplicate_count": payload["exact_duplicate_count"],
        "failure_count": payload["failure_count"],
        "failures": failures,
        "passed": payload["passed"],
        "out": str(REPORT.relative_to(ROOT)).replace("\\", "/"),
    }, indent=2, ensure_ascii=False))
    for error in errors:
        print(" -", error)
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
