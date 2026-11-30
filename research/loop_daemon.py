"""Run consecutive self-edit cycles until one beats the parent.

Each cycle is the existing `self_edit_cycle.py` pipeline: optional generation,
optional model proposal, train echo, bundle router, full gate, registry. The
daemon stops at the first candidate whose report says `release_ok: true`.
Publishing remains behind `--execute-release` and `--publish`.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-both", type=float, required=True)
    parser.add_argument("--parent-drift", type=float, required=True)
    parser.add_argument("--parent-final", type=float, required=True)
    parser.add_argument("--seeds", nargs="+", type=int, default=[31, 37, 41])
    parser.add_argument("--data", nargs="*", default=["data/self_edit_cycle3/train.jsonl"])
    parser.add_argument("--generate-from", default="")
    parser.add_argument("--seeds-file", default="data/self_edit_seeds_v2.jsonl")
    parser.add_argument("--propose", action="store_true")
    parser.add_argument("--metrics", default="")
    parser.add_argument("--base", default="checkpoints/atom-zero-150m-crisis-topup-v1")
    parser.add_argument("--name-prefix", default="loop")
    parser.add_argument("--version-prefix", default="3.5.1-cycle")
    parser.add_argument("--card", default="")
    parser.add_argument("--notes", default="")
    parser.add_argument("--bump-from", default="")
    parser.add_argument("--execute-release", action="store_true")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.publish and not args.execute_release:
        parser.error("--publish requires --execute-release")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = {"parent": args.parent, "started": stamp, "cycles": []}

    for seed in args.seeds:
        name = f"{args.name_prefix}-s{seed}"
        work = ROOT / f"checkpoints/self-edit-{name}"
        command = [
            sys.executable, "research/self_edit_cycle.py",
            "--name", name, "--base", args.base, "--parent", args.parent,
            "--seed", str(seed),
            "--version", f"{args.version_prefix}-s{seed}",
            "--parent-both", str(args.parent_both),
            "--parent-drift", str(args.parent_drift),
            "--parent-final", str(args.parent_final),
            "--data", *args.data,
        ]
        if args.generate_from:
            command += ["--generate-from", args.generate_from,
                        "--seeds", args.seeds_file]
        if args.propose:
            command += ["--propose"]
            if args.metrics:
                command += ["--metrics", args.metrics]
        if args.execute_release:
            command += ["--execute-release", "--card", args.card,
                        "--notes", args.notes]
            if args.bump_from:
                command += ["--bump-from", args.bump_from]
            if args.publish:
                command += ["--publish"]
        if args.dry_run:
            print("+", " ".join(command), flush=True)
            summary["cycles"].append({"seed": seed, "dry_run": True,
                                      "command": command})
            continue

        proc = subprocess.run(command, cwd=ROOT)
        report_path = work / "report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) \
            if report_path.is_file() else {}
        row = {"seed": seed, "returncode": proc.returncode, "report": report}
        summary["cycles"].append(row)
        print(json.dumps(row, indent=2, sort_keys=True), flush=True)
        if report.get("release_ok"):
            summary["winner"] = report
            break
        if proc.returncode not in (0, 2):
            break

    if not args.dry_run:
        out = ROOT / f"research/results/loop_daemon_{stamp}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
        print("summary:", out, flush=True)
    return 0 if summary.get("winner") or args.dry_run else 2


if __name__ == "__main__":
    raise SystemExit(main())
