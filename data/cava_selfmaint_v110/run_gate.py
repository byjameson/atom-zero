"""Run the prepared budget amount-ordering repair."""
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

HERE = Path(__file__).resolve().parent
ROOT = (HERE.parents[2]
        if HERE.parent.name.startswith("prepared_next_gates")
        else HERE.parents[1])
DATA = HERE
SHORT = "numeric_router_budget_amount_order"
WORK = (HERE.parent / "worktrees" / SHORT
        if HERE.parent.name.startswith("prepared_next_gates")
        else ROOT / "tmp" / ("cava_gate_" + HERE.name))
RESULTS = DATA / "results"
AGENT = ROOT / "research" / "cava_function_agent.py"
BASE_COMMIT = "f3715f29"
CONTRACT = (
    "In route_numeric's budget block, keep the outer _MONEY_ASK_RE guard, the "
    "earlier-turn branch and the final _budget_answer call, but stop treating "
    "two amounts in the last turn as always limit-first and spend-last. Find "
    "the budget/limit marker with _MONEY_LIMIT_RE, search _MONEY_RE from the "
    "marker start, and when an amount follows the marker use it as limit and "
    "the other amount as spend. Keep the old limit=first, spend=last fallback "
    "when no amount is found. 'Can I spend $300 if my budget is $500?' and "
    "'Can I spend $300? My budget is $500.' must answer Yes within the $500 "
    "budget; $650 against that budget must be over by $150. Keep the returned "
    "dict shape and the time branch unchanged. Replace only the selected "
    "budget if block."
)
TASKS = [
    ("t1", "t1_task_atomicity.md", "test_t1.py",
     ["--replace-region",
      "src/atomzero/numeric_router.py:route_numeric:find:if _MONEY_ASK_RE.search(last):",
      "--preserve", "_MONEY_ASK_RE",
      "--preserve", "earlier_money",
      "--preserve", "_MONEY_RE",
      "--preserve", "last_money",
      "--preserve", "_MONEY_LIMIT_RE",
      "--preserve", "_amount",
      "--preserve", "limit",
      "--preserve", "spend",
      "--preserve", "_budget_answer",
      "--contract", CONTRACT]),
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
    issue_source = DATA / issue
    if not issue_source.is_file():
        issue_source = DATA / "issues" / issue
    (path / "ISSUE.md").write_text(
        issue_source.read_text(encoding="utf-8"),
        encoding="utf-8")
    target = path / "tests" / f"test_prepared_{SHORT}_{name}.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        (DATA / "hidden" / test).read_text(encoding="utf-8"),
        encoding="utf-8")
    return path


def run_task(name: str, issue: str, test: str, targets: list[str],
             url: str, max_repairs: int, timeout: int) -> dict:
    out_dir = RESULTS / name
    out_dir.mkdir(parents=True, exist_ok=True)
    path = prepare(name, issue, test)
    test_cmd = f"python -m pytest tests/test_prepared_{SHORT}_{name}.py -q"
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
        "in_progress_trace": bool(data.get("in_progress")),
    }
    (out_dir / "result.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    _remove_worktree(path)
    return record


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--max-repairs", type=int, default=1)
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
        "gate": "cava_selfmaint_v110",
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
