"""Run the six frozen Cava self-maintenance tasks in isolated worktrees.

Each task gets a detached worktree at BASE_COMMIT, the issue text and its
hidden test. The agent patches source files only; the hidden test is copied in
before the run so the baseline failure is visible, and it is read-only for the
agent. Results, traces and diffs are written under data/cava_selfmaint_v1/.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "cava_selfmaint_v1"
WORK = ROOT / "tmp" / "cava_gate"
RESULTS = DATA / "results"
AGENT = ROOT / "research" / "cava_repo_agent.py"
BASE_COMMIT = "0cfa8bd"
DEFAULT_URL = ("https://cant-actress-telecharger-solomon.trycloudflare.com/"
               "generate")
TASKS = [
    ("t1", "t1_tools_describe.md", "test_t1.py"),
    ("t2", "t2_check_summary.md", "test_t2.py"),
    ("t3", "t3_memory_snapshot.md", "test_t3.py"),
    ("t4", "t4_sandbox_timing.md", "test_t4.py"),
    ("t5", "t5_priority_due.md", "test_t5.py"),
    ("t6", "t6_claims_export.md", "test_t6.py"),
]


def _run(command, cwd, timeout=None):
    return subprocess.run(
        command, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def _remove_worktree(path: Path) -> None:
    if not path.exists():
        return
    _run(["git", "worktree", "remove", "--force", str(path)], ROOT)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def prepare(name: str, issue: str, test: str, keep: bool = False) -> Path:
    path = WORK / name
    _remove_worktree(path)
    result = _run(["git", "worktree", "add", "--detach", str(path),
                   BASE_COMMIT], ROOT)
    if result.returncode != 0:
        raise SystemExit(f"worktree add failed for {name}: {result.stderr}")
    (path / "ISSUE.md").write_text(
        (DATA / "issues" / issue).read_text(encoding="utf-8"),
        encoding="utf-8")
    target = path / "tests" / f"test_cava_{name}.py"
    target.write_text(
        (DATA / "hidden" / test).read_text(encoding="utf-8"),
        encoding="utf-8")
    return path


def run_task(name: str, issue: str, test: str, url: str,
             max_steps: int, timeout: int, keep: bool) -> dict:
    out_dir = RESULTS / name
    out_dir.mkdir(parents=True, exist_ok=True)
    path = prepare(name, issue, test, keep=keep)
    test_cmd = f"python -m pytest tests/test_cava_{name}.py -q"
    trace = out_dir / "trace.json"
    command = [
        sys.executable, str(AGENT),
        "--workspace", str(path),
        "--issue", str(path / "ISSUE.md"),
        "--test-cmd", test_cmd,
        "--url", url,
        "--max-steps", str(max_steps),
        "--out", str(trace),
    ]
    started = time.time()
    try:
        proc = _run(command, ROOT, timeout=timeout)
        exit_code = proc.returncode
        stderr = (proc.stderr or "")[-3000:]
    except subprocess.TimeoutExpired:
        exit_code = 124
        stderr = f"runner timeout after {timeout}s"
    elapsed = round(time.time() - started, 1)
    data = {}
    if trace.exists():
        try:
            data = json.loads(trace.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
    diff = _run(["git", "diff"], path).stdout
    (out_dir / "diff.patch").write_text(diff, encoding="utf-8")
    status = _run(["git", "status", "--porcelain"], path).stdout
    (out_dir / "status.txt").write_text(status, encoding="utf-8")
    record = {
        "task": name,
        "passed": bool(data.get("passed", False)),
        "exit_code": exit_code,
        "elapsed_seconds": elapsed,
        "model_calls": data.get("model_calls", 0),
        "error": data.get("error", ""),
        "stderr_tail": stderr,
        "test_cmd": test_cmd,
        "diff_lines": len(diff.splitlines()),
        "trace": str(trace.relative_to(ROOT)),
    }
    (out_dir / "result.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    if not keep:
        _remove_worktree(path)
    return record


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="", help="comma separated task ids")
    parser.add_argument("--max-steps", type=int, default=14)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--url", default=os.environ.get(
        "ATOMZERO_GENERATE_URL", DEFAULT_URL))
    args = parser.parse_args(argv)
    only = {part.strip() for part in args.only.split(",") if part.strip()}
    RESULTS.mkdir(parents=True, exist_ok=True)
    records = []
    started = time.time()
    for name, issue, test in TASKS:
        if only and name not in only:
            continue
        print(f"[{name}] start", flush=True)
        record = run_task(name, issue, test, args.url, args.max_steps,
                          args.timeout, args.keep)
        print(f"[{name}] passed={record['passed']} "
              f"calls={record['model_calls']} "
              f"elapsed={record['elapsed_seconds']}s", flush=True)
        records.append(record)
    summary = {
        "base_commit": BASE_COMMIT,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wall_seconds": round(time.time() - started, 1),
        "passed": sum(1 for row in records if row["passed"]),
        "total": len(records),
        "tasks": records,
    }
    (RESULTS / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in
                      ("passed", "total", "wall_seconds")}), flush=True)
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
