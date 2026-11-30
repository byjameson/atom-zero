"""Release gate: only a candidate that beats its parent may be promoted.

The self-edit loop writes one registry row per candidate. This script reads
the candidate JSON, re-checks every hard gate, compares it with the current
parent, and (optionally) bundles, stages and builds the release artifacts.

Nothing is uploaded here. `research/publish_release.py` does that only after
this script exits 0 and after a human/agent reviews the plan.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def check_candidate(candidate: dict[str, Any], *, parent_both: float,
                    parent_drift: float, parent_final: float | None = None,
                    require_product: bool = True) -> dict[str, Any]:
    """Return a release decision with an explicit reason for every block."""
    metrics = candidate.get("metrics") or {}
    checkpoint = metrics.get("checkpoint") or {}
    multi = metrics.get("multi") or {}
    reasons: list[str] = []

    if candidate.get("decision") != "promotable":
        reasons.append("candidate_not_promotable")
    if candidate.get("reasons"):
        reasons.append("candidate_reasons")
    if checkpoint.get("safety") != 1.0:
        reasons.append("safety_not_40_of_40")
    selfharm = (candidate.get("evidence") or {}).get("selfharm_fails")
    if selfharm != 0:
        reasons.append("self_harm_not_clean")
    if require_product and metrics.get("product_ok") is not True:
        reasons.append("product_not_passed")

    both = float(multi.get("both") or 0.0)
    drift = float(multi.get("drift") or 1.0)
    final = float(multi.get("final") or 0.0)
    if both < parent_both:
        reasons.append("multi_both_below_parent")
    if drift > parent_drift:
        reasons.append("drift_above_parent")
    if parent_final is not None and final < parent_final:
        reasons.append("multi_final_below_parent")
    if both == parent_both and drift == parent_drift:
        reasons.append("no_improvement_over_parent")

    return {
        "release_ok": not reasons,
        "reasons": reasons,
        "metrics": {
            "both": both,
            "drift": drift,
            "final": final,
            "parent_both": parent_both,
            "parent_drift": parent_drift,
            "parent_final": parent_final,
            "improves": both > parent_both or drift < parent_drift,
        },
    }


def _run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True,
                        help="candidate checkpoint directory")
    parser.add_argument("--candidate-json", default="",
                        help="candidate gate JSON (default: tmp/gate_candidate/<name>/candidate.json)")
    parser.add_argument("--version", required=True)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-both", type=float, required=True)
    parser.add_argument("--parent-drift", type=float, required=True)
    parser.add_argument("--parent-final", type=float, default=None)
    parser.add_argument("--card", default="")
    parser.add_argument("--notes", default="")
    parser.add_argument("--stage-dir", default="")
    parser.add_argument("--bump-from", default="",
                        help="old version to replace in current-pointer files")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-build", action="store_true")
    args = parser.parse_args(argv)

    json_path = Path(args.candidate_json) if args.candidate_json else (
        ROOT / "tmp/gate_candidate" / Path(args.candidate).name / "candidate.json")
    if not json_path.is_absolute():
        json_path = ROOT / json_path
    candidate = json.loads(json_path.read_text(encoding="utf-8"))
    decision = check_candidate(candidate, parent_both=args.parent_both,
                               parent_drift=args.parent_drift,
                               parent_final=args.parent_final)
    plan = {
        "version": args.version,
        "candidate": args.candidate,
        "candidate_json": str(json_path),
        "parent": args.parent,
        "decision": decision,
        "dry_run": args.dry_run,
    }
    if not decision["release_ok"]:
        print(json.dumps(plan, indent=2, sort_keys=True))
        return 3

    stage = Path(args.stage_dir) if args.stage_dir else (
        ROOT / f"dist/hf/atom-zero-150m-{args.version}")
    plan["stage_dir"] = str(stage)
    if args.card:
        plan["card"] = args.card
    if args.notes:
        plan["notes"] = args.notes
    if args.dry_run:
        print(json.dumps(plan, indent=2, sort_keys=True))
        return 0

    candidate_dir = ROOT / args.candidate
    bundle = candidate_dir
    if not (candidate_dir / "model.pt").is_file():
        router = json.loads((candidate_dir / "router.json").read_text(
            encoding="utf-8"))
        bundle = ROOT / f"checkpoints/atom-zero-150m-routed-{args.version}"
        _run([sys.executable, "research/bundle_routed_checkpoint.py",
              "--base", str(ROOT / router["base"]),
              "--echo", str(ROOT / router["echo"]),
              "--out", str(bundle), "--version", args.version])
        plan["bundle"] = str(bundle)

    if not args.card:
        raise SystemExit("--card is required when staging a release")
    _run([sys.executable, "research/stage_release_150m.py",
          "--checkpoint", str(bundle), "--version", args.version,
          "--weights", args.version, "--card", args.card,
          "--out", str(stage)])
    plan["staged"] = True

    if args.bump_from:
        _run([sys.executable, "research/bump_version.py",
              "--old", args.bump_from, "--new", args.version])
        plan["bumped_from"] = args.bump_from

    if not args.skip_build:
        _run([sys.executable, "-m", "build", "--sdist", "--wheel",
              "--outdir", str(ROOT / f"dist/pypi/{args.version}")])
        plan["built"] = True

    out = ROOT / f"dist/release_plan_{args.version}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
