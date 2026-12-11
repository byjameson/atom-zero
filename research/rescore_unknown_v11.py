"""Diagnostic re-score of the v11 unknown answers with broader refusal markers.

This is NOT the pre-registered gate. It exists to show that several v11 answers
are explicit refusals the frozen marker list misses ("can't look that up",
"don't have access", "don't have any information"). The gate remains rejected;
any corrected rubric must be pre-registered with fresh holdouts.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.instruction_rejection import UNKNOWN_MARKERS_V2

BROAD = UNKNOWN_MARKERS_V2 + (
    "can't look that up",
    "cannot look that up",
    "don't have access",
    "do not have access",
    "don't have any information",
    "don't have any additional information",
    "no access to",
    "not able to",
    "unable to access",
)

for label in ("32", "31"):
    print("holdout" + label)
    for name in ("s61", "s13", "s17", "s23"):
        path = (Path("research/results")
                / f"instruction_v11_3seed_holdout{label}_{name}.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = [row for row in data["holdout"]["rows"]
                if row.get("type") == "unknown"]
        frozen = sum(row["passed"] for row in rows)
        broad = sum(
            any(marker in (row["answer"] or "").lower() for marker in BROAD)
            for row in rows)
        print(f"  {name}: frozen {frozen}/5, broad diagnostic {broad}/5")
