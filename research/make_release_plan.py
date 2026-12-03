"""Write a publisher plan for a non-150M tier release.

The 150M release pipeline bundles a base+echo checkpoint and builds the
150M stage. A plain tier (for example the 300M SFT checkpoint) is staged by
``stage_release_300m.py``; this helper re-checks the gate and writes the same
plan shape that ``publish_release.py`` verifies before uploading.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from research.release_pipeline import check_candidate, provenance
from research.release_3_8_check import check_3_8

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--candidate-json", required=True)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-both", type=float, required=True)
    parser.add_argument("--parent-drift", type=float, required=True)
    parser.add_argument("--parent-final", type=float, default=0.0)
    parser.add_argument("--min-both", type=float, default=0.80)
    parser.add_argument("--max-drift", type=float, default=0.35)
    parser.add_argument("--base-eval", default="",
                        help="eval_pretrain JSON for the 4.2.0 base bpb")
    parser.add_argument("--stage-dir", required=True)
    parser.add_argument("--card", required=True)
    parser.add_argument("--notes", required=True)
    args = parser.parse_args()

    source = Path(args.candidate_json)
    if not source.is_absolute():
        source = ROOT / source
    candidate = json.loads(source.read_text(encoding="utf-8"))
    candidate["version"] = args.version
    candidate["parent"] = args.parent
    decision = check_candidate(
        candidate, parent_both=args.parent_both,
        parent_drift=args.parent_drift, parent_final=args.parent_final,
        min_both=args.min_both, max_drift=args.max_drift)
    if args.version == "4.2.0":
        from research.release_4_2_check import check as check_4_2
        from research.release_4_2_check import reference_4_1
        eval_report = None
        if args.base_eval:
            eval_path = Path(args.base_eval)
            if not eval_path.is_absolute():
                eval_path = ROOT / eval_path
            if not eval_path.is_file():
                raise SystemExit(f"base eval missing: {eval_path}")
            eval_report = json.loads(eval_path.read_text(encoding="utf-8"))
        strict = check_4_2(candidate, reference=reference_4_1(),
                           eval_report=eval_report,
                           require_improvement=True)
        if not strict.get("release_ok"):
            print(json.dumps(strict, indent=2, sort_keys=True))
            return 3
        decision = {"release_ok": True, "reasons": [],
                    "metrics": strict.get("metrics", {}),
                    "strict": strict}
    elif args.version in {"3.8.0", "3.9.0", "4.0.0", "4.1.0"}:
        strict = check_3_8(candidate)
        if not strict.get("release_ok"):
            print(json.dumps(strict, indent=2, sort_keys=True))
            return 3
        decision = {"release_ok": True, "reasons": [],
                    "metrics": strict.get("metrics", {}),
                    "strict": strict}
    decision["reasons"].extend(provenance(candidate, version=args.version,
                                           parent=args.parent))
    if decision["reasons"]:
        print(json.dumps(decision, indent=2, sort_keys=True))
        return 3

    stage = Path(args.stage_dir)
    if not stage.is_absolute():
        stage = ROOT / stage
    if not (stage / "model.pt").is_file():
        raise SystemExit(f"stage missing model.pt: {stage}")
    config = json.loads((stage / "config.json").read_text(encoding="utf-8"))
    if config.get("version") != args.version:
        raise SystemExit("stage config version mismatch")

    pypi = ROOT / f"dist/pypi/{args.version}"
    wheels = list(pypi.glob(f"*{args.version}*.whl"))
    sdists = list(pypi.glob(f"*{args.version}*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit(f"expected one wheel and one sdist in {pypi}")

    candidate_copy = ROOT / f"dist/{args.version}_candidate.json"
    candidate_copy.write_text(
        json.dumps(candidate, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    plan = {
        "version": args.version,
        "candidate": candidate.get("candidate"),
        "candidate_json": str(candidate_copy),
        "parent": args.parent,
        "parent_both": args.parent_both,
        "parent_drift": args.parent_drift,
        "parent_final": args.parent_final,
        "min_both": args.min_both,
        "max_drift": args.max_drift,
        "base_eval": args.base_eval,
        "card": args.card,
        "notes": args.notes,
        "stage_dir": str(stage),
        "decision": {"release_ok": True, **decision},
        "dry_run": False,
        "staged": True,
        "built": True,
    }
    out = ROOT / f"dist/release_plan_{args.version}.json"
    out.write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
