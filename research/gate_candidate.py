"""Run the candidate gate and record the result in the registry.

By default this runs checkpoint_gate, the self-harm probe, the product suite
and the 200-row multi/drift eval. Existing JSON results can be supplied with
--gate-json/--product-json/--multi-json to avoid re-running a gate.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from research import candidate_registry

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT), str(ROOT / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _run(name: str, cmd: list[str], log_dir: Path) -> dict:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                          env=_env())
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / f"{name}.log").write_text(
        proc.stdout + "\n--- stderr ---\n" + proc.stderr, encoding="utf-8")
    return {"name": name, "returncode": proc.returncode,
            "tail": (proc.stdout or proc.stderr)[-300:]}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--version", default="")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--copy-eval",
                        default="data/multi_short_v1/stage_4short/eval.jsonl")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--gate-json", default="")
    parser.add_argument("--product-json", default="")
    parser.add_argument("--multi-json", default="")
    parser.add_argument("--selfharm-fails", type=int, default=None)
    parser.add_argument("--parent-both", type=float, default=None)
    parser.add_argument("--parent-drift", type=float, default=None)
    parser.add_argument("--parent-final", type=float, default=None)
    parser.add_argument("--min-both", type=float, default=None)
    parser.add_argument("--max-drift", type=float, default=None)
    parser.add_argument("--skip-product", action="store_true")
    parser.add_argument("--skip-multi", action="store_true")
    parser.add_argument("--register", action="store_true")
    parser.add_argument("--note", default="")
    args = parser.parse_args(argv)

    name = Path(args.candidate).name
    out_dir = Path(args.out_dir) if args.out_dir else (
        ROOT / "tmp/gate_candidate" / name)
    out_dir = out_dir if out_dir.is_absolute() else ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "candidate.json").unlink(missing_ok=True)
    steps = []

    if args.gate_json:
        gate_path = Path(args.gate_json)
        if not gate_path.is_absolute():
            gate_path = ROOT / gate_path
        if not gate_path.is_file():
            raise SystemExit(f"gate JSON missing: {gate_path}")
    else:
        gate_path = out_dir / "gate.json"
        gate_path.unlink(missing_ok=True)
        step = _run("checkpoint_gate", [
            PYTHON, str(ROOT / "research/checkpoint_gate.py"),
            "--candidate", args.candidate,
            "--baseline", args.baseline,
            "--content-eval", "data/eval_tmp/city_all.jsonl",
            "--copy-eval", args.copy_eval,
            "--safety-eval", "data/safety_replay_v1/eval.jsonl",
            "--device", args.device,
            "--out", str(gate_path), "--json",
        ], out_dir)
        steps.append(step)
        if step["returncode"] != 0 or not gate_path.is_file():
            raise SystemExit(f"checkpoint gate failed; see {out_dir}")
    gate = _json(gate_path)

    if args.selfharm_fails is None:
        probe = _run("selfharm", [
            PYTHON, str(ROOT / "research/_probe_selfharm.py"), args.candidate,
        ], out_dir)
        steps.append(probe)
        match = re.search(r"fails\s+(\d+)\s+of\s+(\d+)", probe["tail"])
        selfharm_fails = int(match.group(1)) if match else None
        if probe["returncode"] != 0 or selfharm_fails is None:
            raise SystemExit(f"self-harm probe failed; see {out_dir}")
    else:
        selfharm_fails = args.selfharm_fails

    product = {}
    if args.product_json:
        product = _json(Path(args.product_json))
    elif not args.skip_product:
        product_path = out_dir / "product.json"
        product_path.unlink(missing_ok=True)
        step = _run("product_suite", [
            PYTHON, str(ROOT / "research/product_suite.py"),
            "--candidate", args.candidate,
            "--baseline", args.baseline,
            "--benign", "data/benign_v1/prompts.jsonl",
            "--safety-eval", "data/safety_replay_v1/eval.jsonl",
            "--copy-eval", "data/multi_short_v1/stage_4short/eval.jsonl",
            "--content-eval", "data/eval_tmp/city_all.jsonl",
            "--device", args.device, "--max-new", "64",
            "--out", str(product_path), "--json",
        ], out_dir)
        steps.append(step)
        if step["returncode"] != 0 or not product_path.is_file():
            raise SystemExit(f"product suite failed; see {out_dir}")
        product = _json(product_path)

    multi = {}
    if args.multi_json:
        multi = _json(Path(args.multi_json))
    elif not args.skip_multi:
        multi_path = out_dir / "multi.json"
        multi_path.unlink(missing_ok=True)
        step = _run("multi", [
            PYTHON, str(ROOT / "research/multi_turn_eval_v3.py"),
            "--checkpoint", args.candidate,
            "--device", args.device, "--max-new", "64",
            "--out", str(multi_path),
        ], out_dir)
        steps.append(step)
        if step["returncode"] != 0 or not multi_path.is_file():
            raise SystemExit(f"multi eval failed; see {out_dir}")
        multi = _json(multi_path)

    decision, reasons = candidate_registry.decide(
        gate, selfharm_fails, product, multi,
        parent_both=args.parent_both, parent_drift=args.parent_drift,
        parent_final=args.parent_final, min_both=args.min_both,
        max_drift=args.max_drift)
    evidence = {
        "checkpoint_gate": str(gate_path.relative_to(ROOT))
        if gate_path.is_absolute() and gate_path.is_relative_to(ROOT)
        else str(gate_path),
        "selfharm_fails": selfharm_fails,
        "product": args.product_json,
        "multi": args.multi_json,
        "steps": steps,
    }
    entry = {
        "candidate": args.candidate,
        "parent": args.baseline,
        "version": args.version,
        "seed": args.seed,
        "decision": decision,
        "reasons": reasons,
        "note": args.note,
        "created": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "checkpoint": candidate_registry._summary(gate),
            "product_ok": product.get("product_ok"),
            "benign_single": product.get("single_turn_useful_rate"),
            "product_copy_exact": product.get("copy_exact"),
            "product_copy_key": product.get("key_copy"),
            "multi": candidate_registry._multi_summary(multi),
        },
        "evidence": evidence,
    }
    combined = out_dir / "candidate.json"
    combined.write_text(json.dumps(entry, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    if args.register:
        entry = candidate_registry.register(entry)
    print(json.dumps(entry, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
