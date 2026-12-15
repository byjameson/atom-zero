"""Run the v20 weekly-review repair with helper source and no-op guard."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "cava_selfmaint_v20"
WORK = ROOT / "tmp" / "cava_gate_v20"
RESULTS = DATA / "results"
AGENT = ROOT / "research" / "cava_function_agent.py"
BASE_COMMIT = "b5f6b696"
CONTRACT = (
    "Exact failing assertions: with now='2026-11-22 09:00', a task completed "
    "2026-11-18T10:00:00 must yield completed_recent == 1 and completed id "
    "[2]; a source created 2026-11-18T10:00:00 must yield "
    "recent_source_count == 1 and [old.txt]; a task completed 2026-11-01 must "
    "stay excluded. Only the cutoff anchor changes. Keep inclusive "
    "comparisons, due/overdue logic, tags, sort order, output keys and text. "
    "Do not mutate session_data or the docs source list. Returning the "
    "current body unchanged is forbidden; the no-op guard rejects it.")
TASKS = [
    ("t1", "t1_weekly_now.md", "test_t1.py",
     ["--replace", "src/atomzero/briefing.py:build_weekly_review",
      "--preserve", "weights_changed",
      "--preserve", "recent_source_count",
      "--preserve", "period_days",
      "--contract", CONTRACT,
      "--helper", "src/atomzero/briefing.py:_task_recent",
      "--helper", "src/atomzero/briefing.py:_source_recent"]),
]


def _run(command, cwd, timeout=None):
    return subprocess.run(
        command, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def preflight(url: str) -> dict:
    root = url.rsplit("/", 1)[0]
    try:
        with urllib.request.urlopen(root + "/health", timeout=30) as response:
            health = json.loads(response.read().decode("utf-8"))
        if not health.get("ok"):
            raise RuntimeError(f"health not ok: {health}")
        body = json.dumps({
            "prompt": "Reply with exactly: OK",
            "max_new": 8,
            "temperature": 0.0,
        }).encode("utf-8")
        request = urllib.request.Request(
            url, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if "text" not in payload:
            raise RuntimeError(f"generate response missing text: {payload}")
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"endpoint preflight failed: {exc}") from exc
    print(f"[preflight] model={health.get('model')} "
          f"text={str(payload['text'])[:40]!r}", flush=True)
    return health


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
    target = path / "tests" / f"test_cava_v20_{name}.py"
    target.write_text(
        (DATA / "hidden" / test).read_text(encoding="utf-8"),
        encoding="utf-8")
    return path


def run_task(name: str, issue: str, test: str, targets: list[str],
             url: str, max_repairs: int, timeout: int) -> dict:
    out_dir = RESULTS / name
    out_dir.mkdir(parents=True, exist_ok=True)
    path = prepare(name, issue, test)
    test_cmd = f"python -m pytest tests/test_cava_v20_{name}.py -q"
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
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--max-repairs", type=int, default=2)
    parser.add_argument("--url", default=os.environ.get(
        "ATOMZERO_GENERATE_URL", ""))
    args = parser.parse_args(argv)
    if not args.url:
        raise SystemExit("--url or ATOMZERO_GENERATE_URL is required")
    health = preflight(args.url)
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
        "gate": "cava_selfmaint_v20",
        "base_commit": BASE_COMMIT,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "wall_seconds": round(time.time() - started, 1),
        "preflight": {"ok": True, "model": health.get("model")},
        "passed": sum(1 for row in records if row["passed"]),
        "total": len(records),
        "bands": {"1": "real fix passes", "0": "blocker"},
        "tasks": records,
    }
    (RESULTS / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in
                      ("passed", "total", "wall_seconds")}), flush=True)
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
