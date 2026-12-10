"""Re-score stored instruction evals after fixing the min_items checker.

Uses the answers already stored in the eval JSON; no model, no GPU. The
holdout check values come from the frozen holdout JSONL and are matched by id.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import (  # noqa: E402
    UNKNOWN_MARKERS, UNKNOWN_MARKERS_V2, check_reply)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rescore(eval_path: Path, holdout_path: Path, out_path: Path) -> dict:
    data = load(eval_path)
    holdout = [json.loads(line) for line in holdout_path.read_text(
        encoding="utf-8").splitlines() if line.strip()]
    by_id = {row["id"]: row for row in holdout}
    rows = data["holdout"]["rows"]
    before = data["holdout"]["passed"]
    changed = []
    for item in rows:
        source = by_id[item["id"]]
        ok, note = check_reply(source, item["answer"], UNKNOWN_MARKERS_V2)
        if bool(item.get("passed")) != bool(ok):
            changed.append({"id": item["id"], "type": item["type"],
                            "before": item.get("passed"), "after": bool(ok),
                            "old_note": item.get("note"), "new_note": note})
        item["passed"] = bool(ok)
        item["note"] = note
    by_type = {}
    for name in dict.fromkeys(item["type"] for item in rows):
        selected = [item for item in rows if item["type"] == name]
        by_type[name] = {"passed": sum(item["passed"] for item in selected),
                         "total": len(selected)}
    passed = sum(item["passed"] for item in rows)
    data["holdout"]["passed"] = passed
    data["holdout"]["rate"] = round(passed / len(rows), 4)
    data["holdout"]["by_type"] = by_type
    data["rescored_with"] = "min_items marker-aware checker"
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return {"eval": str(eval_path), "before": before, "after": passed,
            "delta": passed - before, "changed": changed, "by_type": by_type}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evals", nargs="+")
    parser.add_argument(
        "--holdout", default=str(ROOT / "data" / "instruction_holdout18.jsonl"))
    parser.add_argument("--suffix", default="_rescored")
    args = parser.parse_args(argv)
    holdout = Path(args.holdout)
    summary = []
    for raw in args.evals:
        path = Path(raw)
        out = path.with_name(path.stem + args.suffix + path.suffix)
        summary.append(rescore(path, holdout, out))
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
