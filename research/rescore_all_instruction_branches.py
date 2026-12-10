"""Compare old vs fixed checker scores on every stored instruction eval."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import research.instruction_rejection as ir  # noqa: E402
BRANCHES = {
    "v1": ("data/instruction_rejection_v1/holdout.jsonl",
           ["research/results/instruction_rejection_v1_s13.json",
            "research/results/instruction_rejection_v1_s17.json",
            "research/results/instruction_rejection_v1_s23.json",
            "research/results/instruction_rejection_v1_s61.json"]),
    "v2": ("data/instruction_rejection_v2/holdout.jsonl",
           ["research/results/instruction_rejection_v2_s13.json",
            "research/results/instruction_rejection_v2_s17.json",
            "research/results/instruction_rejection_v2_s23.json",
            "research/results/instruction_rejection_v2_s61.json"]),
    "v3": ("data/instruction_holdout15.jsonl",
           ["research/results/instruction_rejection_v3_s13.json",
            "research/results/instruction_rejection_v3_s17.json",
            "research/results/instruction_rejection_v3_s23.json",
            "research/results/instruction_rejection_v3_s61.json"]),
    "v4": ("data/instruction_holdout16.jsonl",
           ["research/results/instruction_rejection_v4_seed17.json",
            "research/results/instruction_rejection_v4_s61.json"]),
    "v5": ("data/instruction_holdout17.jsonl",
           ["research/results/instruction_rejection_v5_s13.json",
            "research/results/instruction_rejection_v5_s17.json",
            "research/results/instruction_rejection_v5_s23.json",
            "research/results/instruction_rejection_v5_s61.json"]),
    "v6": ("data/instruction_holdout18.jsonl",
           ["research/results/instruction_rejection_v6_s61.json"]),
}

NEW = ir.list_items


def old_list_items(text: str) -> int:
    parts = re.split(r",|;|\band\b", text or "", flags=re.IGNORECASE)
    return len([part for part in parts if ir.words(part)])


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rescore(eval_data: dict, holdout: dict, markers) -> dict:
    changed = []
    passed = 0
    for row in eval_data["holdout"]["rows"]:
        source = holdout[row["id"]]
        ok, note = ir.check_reply(source, row["answer"], markers)
        passed += bool(ok)
        if bool(row.get("passed")) != bool(ok):
            changed.append({"id": row["id"], "type": row["type"],
                            "old": row.get("passed"), "new": bool(ok),
                            "old_note": row.get("note"), "new_note": note})
    return {"passed": passed, "changed": changed}


rows = []
for branch, (holdout_path, eval_paths) in BRANCHES.items():
    holdout = {row["id"]: row for row in (
        json.loads(line) for line in (ROOT / holdout_path).read_text(
            encoding="utf-8").splitlines() if line.strip())}
    for eval_path in eval_paths:
        data = load(ROOT / eval_path)
        ir.list_items = old_list_items
        old = rescore(data, holdout, ir.UNKNOWN_MARKERS)
        ir.list_items = NEW
        new_default = rescore(data, holdout, ir.UNKNOWN_MARKERS)
        new_v2 = rescore(data, holdout, ir.UNKNOWN_MARKERS_V2)
        rows.append({
            "branch": branch, "eval": Path(eval_path).name,
            "stored": data["holdout"]["passed"],
            "old_recomputed": old["passed"],
            "new_default": new_default["passed"],
            "new_v2": new_v2["passed"],
            "delta_vs_stored_v2": new_v2["passed"] - data["holdout"]["passed"],
            "changed": new_v2["changed"],
        })

out = ROOT / "research" / "results" / "checker_fix_rescore_all.json"
out.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n",
               encoding="utf-8")
for row in rows:
    print(f"{row['branch']:2} {row['eval']:42} stored={row['stored']:2} "
          f"old={row['old_recomputed']:2} new_default={row['new_default']:2} "
          f"new_v2={row['new_v2']:2} delta={row['delta_vs_stored_v2']:+d}")
print("saved", out)
