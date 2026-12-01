"""Wait for the downloaded v4 checkpoint, then finalize, SFT and gate it.

This does not publish anything. It stops if the raw-loss finalize check fails,
and it records every stage in ``pipeline.json`` for the release decision.

Usage:
  python scripts/vastai/run_v4_pipeline.py --execute
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))
DEFAULT_RUN_ROOT = ROOT / "dist/vastai/runs"
DEFAULT_OUT = ROOT / "checkpoints/atom-zero-300m-v4"
DEFAULT_SFT = ROOT / "checkpoints/atom-zero-300m-v4-sft"
GATE_OUT = ROOT / "tmp/gate_candidate/atom-zero-300m-v4-sft"


def env() -> dict[str, str]:
    value = dict(os.environ)
    value["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT), str(ROOT / "src"), value.get("PYTHONPATH", "")])
    value["PYTHONIOENCODING"] = "utf-8"
    return value


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def newest_run_dir(root: Path) -> Path:
    """The launcher creates one timestamped run directory; pick the newest."""
    candidates = [path for path in root.iterdir() if path.is_dir()]
    if not candidates:
        raise SystemExit(f"no run directories under {root}")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def run_stage(name: str, command: list[str]) -> int:
    print(json.dumps({"stage": name, "started": now(),
                      "command": command}), flush=True)
    proc = subprocess.run(command, cwd=ROOT, env=env())
    print(json.dumps({"stage": name, "returncode": proc.returncode,
                      "finished": now()}), flush=True)
    return proc.returncode


def wait_for_checkpoint(run_dir: Path, timeout_hours: float) -> Path:
    model = run_dir / "atom-zero-300m-v4/model.pt"
    summary = run_dir / "summary.json"
    deadline = time.time() + timeout_hours * 3600
    stable: int | None = None
    while time.time() < deadline:
        if summary.is_file() and model.is_file():
            size = model.stat().st_size
            if size > 1_000_000_000 and size == stable:
                print(json.dumps({"checkpoint_ready": str(model),
                                  "bytes": size}), flush=True)
                return model
            stable = size
        print(json.dumps({"waiting": str(model), "at": now()}), flush=True)
        time.sleep(60)
    raise SystemExit(f"checkpoint did not arrive within {timeout_hours} h")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", default="",
                        help="timestamped launcher run dir; default newest")
    parser.add_argument("--run-root", default=str(DEFAULT_RUN_ROOT))
    parser.add_argument("--checkpoint-out", default=str(DEFAULT_OUT))
    parser.add_argument("--sft-out", default=str(DEFAULT_SFT))
    parser.add_argument("--timeout-hours", type=float, default=12.0)
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--lr", type=float, default=2e-6)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    run_dir = (Path(args.run_dir) if args.run_dir
               else newest_run_dir(Path(args.run_root)))
    out = Path(args.checkpoint_out)
    tokenizer = ROOT / "data/chat_en_bpe8k.json"
    if not tokenizer.is_file():
        raise SystemExit(f"missing tokenizer: {tokenizer}")
    sft = Path(args.sft_out)
    finalize = ROOT / "scripts/vastai/finalize_v4.py"
    finetune = ROOT / "research/finetune_copy_control.py"
    gate = ROOT / "research/gate_candidate.py"
    sft_cmd = [
        sys.executable, str(finetune),
        "--base", str(out),
        "--train", str(ROOT / "data/sft_300m_v4/train.jsonl"),
        "--eval", str(ROOT / "data/sft_300m_v4/eval_heldout.jsonl"),
        "--out", str(sft),
        "--steps", str(args.steps), "--lr", str(args.lr),
        "--batch-size", "1", "--max-seq", "256",
        "--content-weight", "2.0", "--seed", "23",
        "--freeze", "first-half",
        "--cache-dir", str(ROOT / "data/pretok/sft_v4"),
        "--device", "cuda",
        "--result", str(ROOT / "research/results/sft300_v4.json"),
        "--comparison", str(ROOT / "research/results/sft300_v4_compare.json"),
    ]
    gate_cmd = [
        sys.executable, str(gate),
        "--candidate", str(sft),
        "--baseline", str(ROOT / "dist/hf/atom-zero-300m-3.6.0"),
        "--version", "300m-v4", "--seed", "23", "--device", "cuda",
        "--copy-eval", str(ROOT / "data/eval_tmp/copy_triage20.jsonl"),
        "--out-dir", str(GATE_OUT), "--register",
        "--parent-both", "0.865", "--parent-drift", "0.305",
        "--parent-final", "0.99", "--min-both", "0.865",
        "--max-drift", "0.305",
        "--note", "300M corpus-v4 1.5B + SFT v4 mix",
    ]
    plan = {"run_dir": str(run_dir), "checkpoint_out": str(out),
            "sft_out": str(sft), "finalize": str(finalize),
            "sft_steps": args.steps, "sft_lr": args.lr,
            "gate_out": str(GATE_OUT), "publish": False}
    print(json.dumps(plan, indent=2), flush=True)
    if not args.execute:
        print("dry run; add --execute to wait and run", flush=True)
        return 0

    model = wait_for_checkpoint(run_dir, args.timeout_hours)
    report: dict = {"started": now(), "checkpoint": str(model),
                    "stages": [], "publish": False}
    if not (out / "model.pt").is_file():
        rc = run_stage("finalize", [
            sys.executable, str(finalize),
            "--run-dir", str(model.parent),
            "--out", str(out),
        ])
        report["stages"].append({"stage": "finalize", "returncode": rc})
        if rc != 0:
            report["status"] = "stopped_finalize"
            (ROOT / "tmp/v4_pipeline.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8")
            return 1
    else:
        report["stages"].append({"stage": "finalize", "skipped": True})

    tokenizer = ROOT / "data/chat_en_bpe8k.json"
    if not (out / "chat_en_bpe8k.json").exists():
        shutil.copy2(tokenizer, out / "chat_en_bpe8k.json")
        report["stages"].append({"stage": "tokenizer_copy", "path": str(out)})

    if not (sft / "model.pt").is_file():
        rc = run_stage("sft", sft_cmd)
        report["stages"].append({"stage": "sft", "returncode": rc})
        if rc != 0:
            report["status"] = "stopped_sft"
            (ROOT / "tmp/v4_pipeline.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8")
            return 1
    else:
        report["stages"].append({"stage": "sft", "skipped": True})

    rc = run_stage("gate", gate_cmd)
    report["stages"].append({"stage": "gate", "returncode": rc})
    candidate_path = GATE_OUT / "candidate.json"
    if candidate_path.is_file():
        candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
        try:
            from release_3_8_check import check_3_8
            decision = check_3_8(candidate)
            candidate["release_ok"] = bool(decision.get("release_ok"))
            candidate["release_decision"] = decision.get("decision")
            candidate["release_reasons"] = decision.get("reasons", [])
            report["release_check"] = decision
        except Exception as exc:
            candidate["release_ok"] = False
            candidate["release_decision"] = "error"
            report["release_check_error"] = (
                f"{type(exc).__name__}: {str(exc)[:200]}")
        report["candidate"] = candidate
        if candidate.get("release_ok"):
            report["status"] = "done"
        elif candidate.get("release_decision") == "hold":
            report["status"] = "gate_hold"
        else:
            report["status"] = "gate_reject"
    else:
        report["status"] = "gate_no_candidate"
    report["finished"] = now()
    (ROOT / "tmp/v4_pipeline.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return 0 if report["status"] == "done" else 2


if __name__ == "__main__":
    raise SystemExit(main())
