"""Bounded unattended runner for validated gate packages.

This is the scheduler skeleton for an unattended loop: it runs a list of
already-validated gates through `research/gate_loop.py`, stops when the pass
rate drops below a threshold or too many gates fail in a row, and always runs
the cleanup callback. It never authors tasks or bypasses the pre-registration.

Usage:
    python research/unattended_loop.py --gates v49,v48 --url https://host \
        --threshold 0.8 --max-failures 2
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.gate_loop import discover, run_gate, validate  # noqa: E402


@dataclass
class SessionResult:
    ran: list[dict]
    stopped_reason: str
    pass_rate: float

    def as_dict(self) -> dict:
        return {"ran": self.ran, "stopped_reason": self.stopped_reason,
                "pass_rate": round(self.pass_rate, 4)}


def run_session(gates: list, url: str, threshold: float = 0.8,
                max_failures: int = 2, run_fn=run_gate,
                cleanup=None, notify=print) -> SessionResult:
    ran: list[dict] = []
    consecutive_failures = 0
    stopped_reason = "completed"
    try:
        for gate in gates:
            problems = validate(gate)
            if problems:
                ran.append({"gate": gate.name, "passed": False,
                            "blocked": "; ".join(problems)})
                notify(f"[skip] {gate.name}: {'; '.join(problems)}")
                continue
            summary = run_fn(gate, url)
            passed = (summary.get("passed") == summary.get("total")
                      and summary.get("total"))
            ran.append({"gate": gate.name, "passed": bool(passed),
                        "passed_tasks": summary.get("passed"),
                        "total": summary.get("total")})
            consecutive_failures = 0 if passed else consecutive_failures + 1
            notify(f"[run] {gate.name}: passed={bool(passed)}")
            executed = [row for row in ran if "blocked" not in row]
            if executed and (sum(1 for row in executed if row["passed"])
                             / len(executed) < threshold):
                stopped_reason = "below-threshold"
                break
            if not passed and consecutive_failures >= max_failures:
                stopped_reason = "too-many-failures"
                break
    finally:
        if cleanup is not None:
            cleanup()
    executed = [row for row in ran if "blocked" not in row]
    if not executed:
        stopped_reason = "no-runnable"
    pass_rate = (sum(1 for row in executed if row["passed"]) / len(executed)
                 if executed else 0.0)
    return SessionResult(ran, stopped_reason, pass_rate)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gates", required=True,
                        help="comma-separated gate directory names")
    parser.add_argument("--url", required=True)
    parser.add_argument("--threshold", type=float, default=0.8)
    parser.add_argument("--max-failures", type=int, default=2)
    parser.add_argument("--out", default="")
    parser.add_argument("--cleanup-cmd", default="",
                        help="shell command to run when the session ends")
    args = parser.parse_args(argv)
    available = {gate.name: gate for gate in
                 discover(ROOT / "data", ROOT / "docs")}
    wanted = [part.strip() for part in args.gates.split(",") if part.strip()]
    missing = [name for name in wanted if name not in available]
    if missing:
        parser.error("unknown gate(s): " + ", ".join(missing))
    selected = [available[name] for name in wanted]
    started = time.time()
    cleanup = None
    if args.cleanup_cmd:
        def cleanup():
            try:
                proc = subprocess.run(args.cleanup_cmd, shell=True)
                print(f"[cleanup] exit={proc.returncode}")
            except OSError as exc:
                print(f"[cleanup] error: {exc}")
            except Exception as exc:
                print(f"[cleanup] error: {exc}")
    result = run_session(selected, args.url, args.threshold,
                         args.max_failures, run_fn=run_gate, cleanup=cleanup)
    payload = result.as_dict()
    payload["wall_seconds"] = round(time.time() - started, 1)
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if result.stopped_reason == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
