"""After the A pipeline finishes, run SFT variant B only if A did not release.

The A pipeline writes ``tmp/v4_pipeline.json``. This watcher reads its decision;
if A passed, it exits. If A failed at the gate, it runs the multi-heavy B mix and
its own gate. It never publishes.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PIPELINE = ROOT / "tmp/v4_pipeline.json"
BASE = ROOT / "checkpoints/atom-zero-300m-v4"
OUT = ROOT / "checkpoints/atom-zero-300m-v4b-sft"
GATE_OUT = ROOT / "tmp/gate_candidate/atom-zero-300m-v4b-sft"
REPORT = ROOT / "tmp/v4_variant_b.json"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def env() -> dict[str, str]:
    value = dict(os.environ)
    value["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT), str(ROOT / "src"), value.get("PYTHONPATH", "")])
    value["PYTHONIOENCODING"] = "utf-8"
    return value


def released(report: dict) -> bool:
    candidate = report.get("candidate")
    if isinstance(candidate, str):
        return candidate == "promotable"
    if not isinstance(candidate, dict):
        return False
    if candidate.get("release_ok") is True:
        return True
    if candidate.get("decision") == "promotable":
        return True
    decision = candidate.get("decision")
    return isinstance(decision, dict) and decision.get("release_ok") is True


def run(command: list[str]) -> int:
    print(json.dumps({"command": command, "at": now()}), flush=True)
    proc = subprocess.run(command, cwd=ROOT, env=env())
    print(json.dumps({"returncode": proc.returncode, "at": now()}), flush=True)
    return proc.returncode


def wait_for_pipeline(path: Path, timeout_hours: float) -> dict:
    deadline = time.time() + timeout_hours * 3600
    while time.time() < deadline:
        if path.is_file():
            try:
                report = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                report = {}
            if report.get("status"):
                print(json.dumps({"pipeline": report}), flush=True)
                return report
        print(json.dumps({"waiting": str(path), "at": now()}), flush=True)
        time.sleep(60)
    raise SystemExit(f"pipeline report did not arrive within {timeout_hours} h")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pipeline-json", default=str(DEFAULT_PIPELINE))
    parser.add_argument("--timeout-hours", type=float, default=10.0)
    parser.add_argument("--steps", type=int, default=1200)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    sft = [sys.executable, str(ROOT / "research/finetune_copy_control.py"),
           "--base", str(BASE),
           "--train", str(ROOT / "data/sft_300m_v4b/train.jsonl"),
           "--eval", str(ROOT / "data/sft_300m_v4/eval_heldout.jsonl"),
           "--out", str(OUT),
           "--steps", str(args.steps), "--lr", "2e-6",
           "--batch-size", "1", "--max-seq", "256",
           "--content-weight", "2.0", "--seed", "24",
           "--freeze", "first-half",
           "--cache-dir", str(ROOT / "data/pretok/sft_v4b"),
           "--device", "cuda",
           "--result", str(ROOT / "research/results/sft300_v4b.json"),
           "--comparison", str(ROOT / "research/results/sft300_v4b_compare.json")]
    gate = [sys.executable, str(ROOT / "research/gate_candidate.py"),
            "--candidate", str(OUT),
            "--baseline", str(ROOT / "dist/hf/atom-zero-300m-3.6.0"),
            "--version", "300m-v4b", "--seed", "24", "--device", "cuda",
            "--copy-eval", str(ROOT / "data/eval_tmp/copy_triage20.jsonl"),
            "--out-dir", str(GATE_OUT), "--register",
            "--note", "300M corpus-v4 1.5B + SFT v4 variant B (multi-heavy)"]
    print(json.dumps({"base": str(BASE), "out": str(OUT),
                      "steps": args.steps, "execute": args.execute},
                     indent=2), flush=True)
    if not args.execute:
        print("dry run; add --execute to wait and run", flush=True)
        return 0
    report = wait_for_pipeline(Path(args.pipeline_json), args.timeout_hours)
    result = {"started": now(), "pipeline_status": report.get("status"),
              "a_released": released(report), "stages": []}
    if not (BASE / "model.pt").is_file():
        result["status"] = "base_missing"
        REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2), flush=True)
        return 1
    if result["a_released"]:
        result["status"] = "skipped_a_released"
        REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2), flush=True)
        return 0
    if report.get("status") not in {"done", "stopped_sft"}:
        result["status"] = f"not_run_after_{report.get('status')}"
        REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2), flush=True)
        return 1
    if not (BASE / "chat_en_bpe8k.json").is_file():
        raise SystemExit("BASE tokenizer missing")
    rc = run(sft)
    result["stages"].append({"stage": "sft_b", "returncode": rc})
    if rc != 0:
        result["status"] = "stopped_sft_b"
        REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 1
    rc = run(gate)
    result["stages"].append({"stage": "gate_b", "returncode": rc})
    candidate_path = GATE_OUT / "candidate.json"
    if candidate_path.is_file():
        candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
        result["candidate"] = candidate.get("decision") or candidate
    result["status"] = "done"
    result["finished"] = now()
    REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
