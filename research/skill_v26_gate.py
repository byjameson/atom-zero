"""Gate for the v26 self-tooling loop.

A pass requires all of: a detected failure cluster, an accepted model-proposed
tool, public/validation/hidden test success, a persisted registry entry with
matching provenance, 100/100 reuse on fresh holdout15, and no regression in the
v25 tool suite. A rejected proposal closes the gate and nothing is released.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loop", default=str(
        ROOT / "research" / "results" / "skill_v26_tool_loop.json"))
    parser.add_argument("--baseline", default=str(
        ROOT / "research" / "results" / "skill_v26_time_baseline.json"))
    parser.add_argument("--registry", default=str(
        ROOT / "data" / "tool_registry"))
    parser.add_argument("--stage", default="",
                        help="required loop stage, e.g. tool-adapter")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    loop = load(Path(args.loop))
    baseline = load(Path(args.baseline))
    discovery = baseline["skills"]["discovery"]
    reasons: list[str] = []
    if args.stage and loop.get("stage") != args.stage:
        reasons.append(f"stage_mismatch:{loop.get('stage')}")
    if args.stage == "tool-adapter":
        teacher_path = Path(args.registry) / "time_add_minutes_teacher.json"
        if not teacher_path.is_file():
            reasons.append("teacher_history_missing")
    if discovery["rate"] >= 0.5:
        reasons.append("no_failure_cluster")
    if not loop.get("accepted"):
        reasons.append("tool_proposal_rejected")

    registry_entry = None
    registry_path = Path(args.registry) / "time_add_minutes.json"
    if registry_path.is_file():
        registry_entry = load(registry_path)
        actual = hashlib.sha256(
            registry_entry["code"].encode("utf-8")).hexdigest()
        if registry_entry.get("code_sha256") != actual:
            reasons.append("registry_code_hash_mismatch")
        if registry_entry.get("status") != "accepted":
            reasons.append("registry_status_not_accepted")
        provenance = registry_entry.get("provenance") or {}
        if provenance.get("attempts", 0) < 1:
            reasons.append("registry_provenance_missing")
    else:
        reasons.append("registry_entry_missing")
    rejected_path = Path(args.registry) / "time_add_minutes_rejected.json"
    if not rejected_path.is_file():
        reasons.append("rejected_history_missing")

    hidden = None
    holdout = (loop.get("holdout17") or loop.get("holdout16")
               or loop.get("holdout15"))
    if loop.get("accepted"):
        attempts = loop.get("attempts", [])
        accepted = next((item for item in attempts
                         if item.get("accepted")), None)
        if accepted is None:
            reasons.append("accepted_attempt_missing")
        else:
            hidden = accepted.get("hidden")
            if not hidden or hidden.get("passed") != hidden.get("total"):
                reasons.append("hidden_tests_failed")
            for name, total in (("public", 6), ("validation", 6)):
                result = accepted.get(name) or {}
                if result.get("passed") != result.get("total"):
                    reasons.append(f"{name}_tests_failed")
        if not holdout or holdout.get("total") != 100 or \
                holdout.get("passed") != 100:
            reasons.append("holdout_not_100")

    v25 = ROOT / "research" / "results" / "skill_v25_tool.json"
    if not v25.is_file():
        reasons.append("v25_tool_evidence_missing")
    else:
        old = load(v25)
        for skill in ("arith", "date"):
            entry = old["skills"].get(skill, {})
            if entry.get("passed") != 100 or entry.get("total") != 100:
                reasons.append(f"v25_{skill}_regression")

    payload = {
        "loop": loop.get("loop", "v26 self-tooling: time.add_minutes"),
        "stage": loop.get("stage", "self-generated"),
        "teacher_model": loop.get("teacher_model"),
        "failure_cluster": {"passed": discovery["passed"],
                            "total": discovery["total"],
                            "rate": discovery["rate"]},
        "attempts": len(loop.get("attempts", [])),
        "proposal_accepted": bool(loop.get("accepted")),
        "hidden": hidden,
        "holdout": None if not holdout else {
            "passed": holdout.get("passed"),
            "total": holdout.get("total"),
        },
        "registry": None if registry_entry is None else {
            "path": str(registry_path),
            "status": registry_entry.get("status"),
            "code_sha256": registry_entry.get("code_sha256"),
            "provenance": registry_entry.get("provenance"),
        },
        "release": {"published": False, "reason": "research gate only"},
        "reasons": reasons,
        "all_passed": not reasons,
        "verdict": (
            ("teacher-assisted tool synthesis passed"
             if loop.get("stage") == "teacher-assisted"
             else "self-tooling loop passed") if not reasons
            else "self-tooling loop rejected or incomplete"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
