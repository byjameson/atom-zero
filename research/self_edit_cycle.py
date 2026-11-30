"""Run one full self-edit cycle: data -> train -> route -> gate -> decision.

The cycle is data-driven: pass one or more JSONL files, a base checkpoint and
the current routed parent. It trains a new echo path, bundles a router, runs
the full `gate_candidate`, and records whether the candidate beats the parent.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT), str(ROOT / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run(cmd: list[str], log: Path) -> None:
    proc = subprocess.run(cmd, cwd=ROOT, env=_env(), capture_output=True,
                          text=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr,
                   encoding="utf-8")
    if proc.returncode != 0:
        raise SystemExit(f"{cmd[1]} failed; see {log}")


def _read_mix(paths: list[str], out: Path, seed: int) -> tuple[int, int]:
    rng = random.Random(seed)
    rows = []
    for path in paths:
        rows.extend(json.loads(line) for line in
                    (ROOT / path).open(encoding="utf-8") if line.strip())
    rng.shuffle(rows)
    split = max(1, int(len(rows) * 0.8))
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("train", rows[:split]), ("eval", rows[split:])):
        with (out / f"{name}.jsonl").open("w", encoding="utf-8",
                                          newline="\n") as fh:
            for row in part:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return split, len(rows) - split


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--base", default="checkpoints/atom-zero-150m-crisis-topup-v1")
    parser.add_argument("--parent", required=True,
                        help="current routed checkpoint to beat")
    parser.add_argument("--data", nargs="+", required=True)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--version", default="")
    parser.add_argument("--parent-both", type=float, required=True)
    parser.add_argument("--parent-drift", type=float, required=True)
    parser.add_argument("--work", default="")
    args = parser.parse_args()

    work = ROOT / (args.work or f"checkpoints/self-edit-{args.name}")
    data = work / "data"
    train, evals = _read_mix(args.data, data, args.seed)
    log = work / "cycle.log"

    echo = work / "echo"
    _run([sys.executable, "research/finetune_copy_control.py",
          "--base", args.base, "--train", str(data / "train.jsonl"),
          "--eval", str(data / "eval.jsonl"), "--out", str(echo),
          "--steps", str(args.steps), "--lr", str(args.lr),
          "--batch-size", "8", "--max-seq", "256", "--content-weight", "2.0",
          "--seed", str(args.seed),
          "--result", str(work / "sft.json"),
          "--comparison", str(work / "compare.json")], log)

    routed = work / "routed"
    _run([sys.executable, "research/make_router_checkpoint.py",
          "--base", args.base, "--echo", str(echo), "--out", str(routed),
          "--version", args.version or args.name], log)

    gate = work / "gate"
    _run([sys.executable, "research/gate_candidate.py",
          "--candidate", str(routed), "--baseline", args.parent,
          "--version", args.version or args.name, "--seed", str(args.seed),
          "--device", "cuda", "--register",
          "--note", f"{args.name}: lr {args.lr}, steps {args.steps}",
          "--out-dir", str(gate)], log)

    candidate = json.loads((gate / "candidate.json").read_text(encoding="utf-8"))
    multi = candidate["metrics"]["multi"]
    both = float(multi.get("both") or 0.0)
    drift = float(multi.get("drift") or 1.0)
    beats = (candidate["decision"] == "promotable"
             and both >= args.parent_both
             and drift <= args.parent_drift)
    report = {
        "name": args.name, "rows": train + evals, "lr": args.lr,
        "steps": args.steps, "candidate": candidate["decision"],
        "both": both, "drift": drift,
        "parent_both": args.parent_both, "parent_drift": args.parent_drift,
        "beats_parent": beats, "promote": beats,
        "reason": ("beats_parent" if beats else "not_better_than_parent"),
    }
    (work / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if beats else 2


if __name__ == "__main__":
    raise SystemExit(main())
