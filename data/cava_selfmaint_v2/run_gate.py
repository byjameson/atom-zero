"""Run the six v2 self-maintenance tasks with the constrained function agent."""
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
DATA = ROOT / "data" / "cava_selfmaint_v2"
WORK = ROOT / "tmp" / "cava_gate_v2"
RESULTS = DATA / "results"
AGENT = ROOT / "research" / "cava_function_agent.py"
BASE_COMMIT = "f63a557"
DEFAULT_URL = ("https://donfi-136-119-137-219.free.pinggy.net/generate")
TASKS = [
    ("t1", "t1_tool_manifest.md", "test_t1.py",
     ["--add", "src/atomzero/accepted_tools.py:tool_manifest"]),
    ("t2", "t2_check_breakdown.md", "test_t2.py",
     ["--add", "src/atomzero/agent_bridge.py:check_breakdown",
      "--replace", "src/atomzero/agent_bridge.py:render_markdown"]),
    ("t3", "t3_memory_summary.md", "test_t3.py",
     ["--add-method",
      "src/atomzero/conversation_memory.py:ConversationMemory.type_totals",
      "--add-method", "src/atomzero/cava_agent.py:CavaAgent.memory_summary"]),
    ("t4", "t4_sandbox_wall.md", "test_t4.py",
     ["--replace", "src/atomzero/sandbox.py:run_tests",
      "--add-method", "research/structured_controller.py:ToolSession.run_tests"]),
    ("t5", "t5_upcoming_task.md", "test_t5.py",
     ["--add", "src/atomzero/priority.py:upcoming_tasks",
      "--add-method", "src/atomzero/cava_agent.py:CavaAgent.upcoming_task"]),
    ("t6", "t6_claim_ids.md", "test_t6.py",
     ["--add", "src/atomzero/claims.py:export_claim_ids"]),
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


def prepare(name: str, issue: str, test: str) -> Path:
    path = WORK / name
    _remove_worktree(path)
    result = _run(["git", "worktree", "add", "--detach", str(path),
                   BASE_COMMIT], ROOT)
    if result.returncode != 0:
        raise SystemExit(f"worktree add failed for {name}: {result.stderr}")
    (path / "ISSUE.md").write_text(
        (DATA / "issues" / issue).read_text(encoding="utf-8"),
        encoding="utf-8")
    target = path / "tests" / f"test_cava_v2_{name}.py"
    target.write_text(
        (DATA / "hidden" / test).read_text(encoding="utf-8"),
        encoding="utf-8")
    return path


def run_task(name: str, issue: str, test: str, targets: list[str],
             url: str, max_repairs: int, timeout: int) -> dict:
    out_dir = RESULTS / name
    out_dir.mkdir(parents=True, exist_ok=True)
    path = prepare(name, issue, test)
    test_cmd = f"python -m pytest tests/test_cava_v2_{name}.py -q"
    trace = out_dir / "trace.json"
    command = [
        sys.executable, str(AGENT),
        "--workspace", str(path),
        "--issue", str(path / "ISSUE.md"),
        "--test-cmd", test_cmd,
        "--url", url,
        "--max-repairs", str(max_repairs),
        "--out", str(trace),
        *targets,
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
    (out_dir / "status.txt").write_text(
        _run(["git", "status", "--porcelain"], path).stdout,
        encoding="utf-8")
    steps = data.get("steps", [])
    calls = sum(1 for step in steps
                if step.get("phase") in ("plan", "model", "repair_model"))
    errors = [str(step.get("error", "")) for step in steps
              if step.get("error")]
    record = {
        "task": name,
        "passed": bool(data.get("passed", False)),
        "exit_code": exit_code,
        "elapsed_seconds": elapsed,
        "model_calls": calls,
        "edit_steps": sum(1 for step in steps
                          if step.get("phase") in ("edit", "repair")),
        "errors": errors[-4:],
        "stderr_tail": stderr,
        "test_cmd": test_cmd,
        "targets": targets,
        "diff_lines": len(diff.splitlines()),
        "trace": str(trace.relative_to(ROOT)),
    }
    (out_dir / "result.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    _remove_worktree(path)
    return record


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="")
    parser.add_argument("--timeout", type=int, default=1500)
    parser.add_argument("--max-repairs", type=int, default=2)
    parser.add_argument("--url", default=os.environ.get(
        "ATOMZERO_GENERATE_URL", DEFAULT_URL))
    args = parser.parse_args(argv)
    only = {part.strip() for part in args.only.split(",") if part.strip()}
    RESULTS.mkdir(parents=True, exist_ok=True)
    records = []
    started = time.time()
    for name, issue, test, targets in TASKS:
        if only and name not in only:
            continue
        print(f"[{name}] start", flush=True)
        record = run_task(name, issue, test, targets, args.url,
                          args.max_repairs, args.timeout)
        print(f"[{name}] passed={record['passed']} "
              f"calls={record['model_calls']} "
              f"elapsed={record['elapsed_seconds']}s", flush=True)
        records.append(record)
    summary = {
        "gate": "cava_selfmaint_v2",
        "base_commit": BASE_COMMIT,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wall_seconds": round(time.time() - started, 1),
        "passed": sum(1 for row in records if row["passed"]),
        "total": len(records),
        "bands": {"5-6": "strong", "3-4": "meaningful",
                  "2": "minimal", "0-1": "blocker"},
        "tasks": records,
    }
    (RESULTS / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in
                      ("passed", "total", "wall_seconds")}), flush=True)
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
