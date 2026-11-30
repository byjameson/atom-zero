"""Run one full self-edit cycle and promote only if it beats the parent.

Pipeline:
  optional data generation -> optional model proposal -> train echo ->
  bundle router -> full gate -> registry -> release gate -> stage/build ->
  optional publish.

The model proposes the configuration; the gate decides. A candidate that only
clears the absolute bars but does not beat the current parent is recorded in
the registry and is not released.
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
sys.path.insert(0, str(ROOT))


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
    if not rows:
        raise SystemExit("no training rows")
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
    parser.add_argument("--data", nargs="*", default=[],
                        help="existing JSONL sources")
    parser.add_argument("--generate-from", default="",
                        help="model that writes new rows from seed prompts")
    parser.add_argument("--seeds", default="data/self_edit_seeds_v2.jsonl")
    parser.add_argument("--propose", action="store_true",
                        help="let the parent choose lr/steps from the menu")
    parser.add_argument("--metrics", default="",
                        help="gate metrics JSON given to the proposal prompt")
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--version", default="")
    parser.add_argument("--parent-both", type=float, required=True)
    parser.add_argument("--parent-drift", type=float, required=True)
    parser.add_argument("--parent-final", type=float, default=None)
    parser.add_argument("--card", default="")
    parser.add_argument("--notes", default="")
    parser.add_argument("--bump-from", default="")
    parser.add_argument("--skip-product", action="store_true",
                        help="screening only; blocks release")
    parser.add_argument("--execute-release", action="store_true",
                        help="bundle and build when the candidate wins")
    parser.add_argument("--publish", action="store_true",
                        help="upload after a winning build (requires tokens)")
    parser.add_argument("--work", default="")
    args = parser.parse_args()
    if args.publish and not args.execute_release:
        parser.error("--publish requires --execute-release")
    if args.execute_release and not (args.version and args.card and args.notes):
        parser.error("--execute-release requires --version, --card and --notes")
    if args.execute_release and args.parent_final is None:
        parser.error("--execute-release requires --parent-final")

    work = ROOT / (args.work or f"checkpoints/self-edit-{args.name}")
    data = work / "data"
    sources = list(args.data)
    log = work / "cycle.log"

    if args.generate_from:
        generated = work / "generated"
        _run([sys.executable, "research/generate_self_edit_cycle.py",
              "--model", args.generate_from, "--seeds", args.seeds,
              "--out", str(generated)], log)
        sources.append(str((generated / "train.jsonl").relative_to(ROOT)))
    if not sources:
        raise SystemExit("give --data or --generate-from")

    train, evals = _read_mix(sources, data, args.seed)

    lr, steps = args.lr, args.steps
    proposal = {}
    if args.propose:
        prop_path = work / "proposal.json"
        _run([sys.executable, "research/propose_edit.py",
              "--base", args.parent, "--metrics", args.metrics,
              "--out", str(prop_path), "--device", "cuda"], log)
        proposal = json.loads(prop_path.read_text(encoding="utf-8"))
        choice = proposal.get("choice") or {}
        lr = float(choice.get("lr") or lr)
        steps = int(choice.get("steps") or steps)

    echo = work / "echo"
    _run([sys.executable, "research/finetune_copy_control.py",
          "--base", args.base, "--train", str(data / "train.jsonl"),
          "--eval", str(data / "eval.jsonl"), "--out", str(echo),
          "--steps", str(steps), "--lr", str(lr),
          "--batch-size", "8", "--max-seq", "256", "--content-weight", "2.0",
          "--seed", str(args.seed),
          "--result", str(work / "sft.json"),
          "--comparison", str(work / "compare.json")], log)

    routed = work / "routed"
    _run([sys.executable, "research/make_router_checkpoint.py",
          "--base", args.base, "--echo", str(echo), "--out", str(routed),
          "--version", args.version or args.name], log)

    gate = work / "gate"
    gate_cmd = [sys.executable, "research/gate_candidate.py",
                "--candidate", str(routed), "--baseline", args.parent,
                "--version", args.version or args.name, "--seed", str(args.seed),
                "--device", "cuda", "--register",
                "--parent-both", str(args.parent_both),
                "--parent-drift", str(args.parent_drift),
                "--min-both", "0.94", "--max-drift", str(args.parent_drift),
                "--note", f"{args.name}: lr {lr}, steps {steps}",
                "--out-dir", str(gate)]
    if args.parent_final is not None:
        gate_cmd += ["--parent-final", str(args.parent_final)]
    if args.skip_product:
        gate_cmd.append("--skip-product")
    _run(gate_cmd, log)

    from research.release_pipeline import check_candidate

    candidate = json.loads((gate / "candidate.json").read_text(encoding="utf-8"))
    decision = check_candidate(candidate, parent_both=args.parent_both,
                               parent_drift=args.parent_drift,
                               parent_final=args.parent_final,
                               require_product=not args.skip_product,
                               min_both=0.94, max_drift=0.19)
    release_ok = bool(decision["release_ok"] and not args.skip_product)
    report = {
        "name": args.name, "rows": train + evals, "lr": lr, "steps": steps,
        "proposal": proposal.get("choice") or {},
        "candidate": candidate["decision"],
        "metrics": candidate["metrics"],
        "release_ok": release_ok,
        "screening_only": args.skip_product,
        "release_reasons": decision["reasons"],
        "parent_both": args.parent_both, "parent_drift": args.parent_drift,
    }
    (work / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))

    if not release_ok:
        return 2
    if not args.execute_release:
        return 0
    _run([sys.executable, "research/release_pipeline.py",
          "--candidate", str(routed), "--candidate-json", str(gate / "candidate.json"),
          "--version", args.version, "--parent", args.parent,
          "--parent-both", str(args.parent_both),
          "--parent-drift", str(args.parent_drift),
          "--parent-final", str(args.parent_final),
          "--min-both", "0.94", "--max-drift", "0.19",
          "--card", args.card, "--notes", args.notes,
          *(["--bump-from", args.bump_from] if args.bump_from else [])], log)
    if args.publish:
        stage = ROOT / f"dist/hf/atom-zero-150m-{args.version}"
        _run([sys.executable, "research/publish_release.py",
              "--version", args.version, "--stage", str(stage),
              "--notes", args.notes, "--execute",
              "--git-add", "pyproject.toml", "src/atomzero/__init__.py",
              "README.md", "docs/MODEL_CARD.md", "docs/MODEL_CARD_150M.md",
              "docs/MODEL_CARD_1.5B.md", "docs/SELF_FEEDING_LOOP.md",
              "research/registry/candidates.jsonl", args.card, args.notes], log)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
