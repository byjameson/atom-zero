"""Build and verify the three v57 repo-level retry-formatter tasks.

Each repo is standard-library only, importable from its own root, and has one
real multi-line logic bug in a single function. queuekit and timekit are
caller/helper cases: failing tests call a wrapper while the bug sits in a
helper one call down, and the test names never mention the helper. matrixkit is
the simple case where failing test names contain the buggy function.

The fixes rewrite one function body and add no module-level imports.

Local only: no GPU, no model runs, no training, no commit, and no
Terminal-Bench data is read.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V57 = ROOT / "data" / "terminal_tool_v57"
REPOS = V57 / "repos"
FIXED = V57 / "fixed"
PRIOR_VERSIONS = tuple(f"v{number}" for number in range(33, 57))

README = """# {name}

{summary}

## Run the tests

From this directory:

    python -m pytest -q

No installation is needed. The code uses only the Python standard library;
pytest is the only external test runner.
"""

TASKS = {
    "queuekit": {
        "summary": "A tiny priority task queue.",
        "mode": "call_graph",
        "wrapper": "TaskQueue.pop_next",
        "helper": "rank",
        "files": {
            "README.md": README.format(
                name="queuekit",
                summary="A tiny priority task queue.",
            ),
            "queuekit/__init__.py": '''"""Small priority task queue example."""
''',
            "queuekit/priority.py": '''"""Priority label ranking."""

LEVELS = ("low", "normal", "high")


def rank(priority):
    """Return the numeric rank of a priority label (higher is more urgent)."""
    score = -1
    for label in LEVELS:
        if label == priority:
            return score
        score -= 1
    raise ValueError("unknown priority: " + str(priority))
''',
            "queuekit/queue.py": '''"""Priority task queue built on the ranking helper."""

from queuekit.priority import rank


class TaskQueue:
    """A small FIFO queue that serves higher priority labels first."""

    def __init__(self):
        self._tasks = []

    def add(self, name, priority="normal"):
        """Append a task after validating its priority label."""
        rank(priority)
        self._tasks.append((name, priority))

    def pop_next(self):
        """Return the highest-priority task name, FIFO on ties."""
        if not self._tasks:
            raise IndexError("empty queue")
        best = 0
        for index in range(1, len(self._tasks)):
            if rank(self._tasks[index][1]) > rank(self._tasks[best][1]):
                best = index
        name, _ = self._tasks.pop(best)
        return name

    def pending(self):
        """Return pending task names in insertion order."""
        return [name for name, _ in self._tasks]
''',
            "tests/test_queue.py": '''import pytest

from queuekit.queue import TaskQueue


def test_pop_next_prefers_high_priority():
    queue = TaskQueue()
    queue.add("low-task", "low")
    queue.add("high-task", "high")
    queue.add("normal-task", "normal")
    assert queue.pop_next() == "high-task"


def test_high_priority_is_served_before_low():
    queue = TaskQueue()
    queue.add("normal-task", "normal")
    queue.add("high-task", "high")
    queue.add("low-task", "low")
    assert queue.pop_next() == "high-task"


def test_pop_next_keeps_fifo_order_within_priority():
    queue = TaskQueue()
    queue.add("first", "normal")
    queue.add("second", "normal")
    assert queue.pop_next() == "first"
    assert queue.pending() == ["second"]


def test_empty_queue_raises_indexerror():
    queue = TaskQueue()
    with pytest.raises(IndexError):
        queue.pop_next()


def test_pending_lists_remaining_tasks():
    queue = TaskQueue()
    queue.add("a", "low")
    queue.add("b", "high")
    assert queue.pending() == ["a", "b"]
''',
        },
        "fixed": {
            "queuekit/priority.py": '''"""Priority label ranking."""

LEVELS = ("low", "normal", "high")


def rank(priority):
    """Return the numeric rank of a priority label (higher is more urgent)."""
    score = 0
    for label in LEVELS:
        if label == priority:
            return score
        score += 1
    raise ValueError("unknown priority: " + str(priority))
''',
        },
    },
    "matrixkit": {
        "summary": "A tiny rectangular matrix toolkit.",
        "mode": "simple",
        "buggy_function": "matmul",
        "files": {
            "README.md": README.format(
                name="matrixkit",
                summary="A tiny rectangular matrix toolkit.",
            ),
            "matrixkit/__init__.py": '''"""Small matrix operations example."""
''',
            "matrixkit/ops.py": '''"""Shape, transpose and multiplication helpers."""


def shape(matrix):
    """Return (rows, columns) for a rectangular matrix."""
    return len(matrix), len(matrix[0]) if matrix else 0


def transpose(matrix):
    """Return the transpose of a rectangular matrix."""
    if not matrix:
        return []
    return [[row[column] for row in matrix]
            for column in range(len(matrix[0]))]


def matmul(left, right):
    """Multiply two rectangular matrices."""
    rows = len(left)
    inner = len(right)
    cols = len(right[0])
    out = []
    total = 0
    for row in range(rows):
        line = []
        for col in range(cols):
            for k in range(inner):
                total += left[row][k] * right[k][col]
            line.append(total)
        out.append(line)
    return out
''',
            "matrixkit/stats.py": '''"""Small matrix statistics."""


def trace(matrix):
    """Return the sum of the main diagonal of a square matrix."""
    return sum(matrix[index][index] for index in range(len(matrix)))
''',
            "tests/test_ops.py": '''from matrixkit.ops import matmul, shape, transpose


def test_shape_of_rectangular_matrix():
    assert shape([[1, 2, 3], [4, 5, 6]]) == (2, 3)


def test_transpose_swaps_rows_and_columns():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_matmul_multiplies_rectangular_matrices():
    left = [[1, 2, 3], [4, 5, 6]]
    right = [[7, 8], [9, 10], [11, 12]]
    assert matmul(left, right) == [[58, 64], [139, 154]]


def test_matmul_with_identity_matrix():
    left = [[1, 2], [3, 4]]
    identity = [[1, 0], [0, 1]]
    assert matmul(left, identity) == [[1, 2], [3, 4]]
''',
            "tests/test_stats.py": '''from matrixkit.stats import trace


def test_trace_sums_main_diagonal():
    assert trace([[1, 2], [3, 4]]) == 5
''',
        },
        "fixed": {
            "matrixkit/ops.py": '''"""Shape, transpose and multiplication helpers."""


def shape(matrix):
    """Return (rows, columns) for a rectangular matrix."""
    return len(matrix), len(matrix[0]) if matrix else 0


def transpose(matrix):
    """Return the transpose of a rectangular matrix."""
    if not matrix:
        return []
    return [[row[column] for row in matrix]
            for column in range(len(matrix[0]))]


def matmul(left, right):
    """Multiply two rectangular matrices."""
    rows = len(left)
    inner = len(right)
    cols = len(right[0])
    out = []
    for row in range(rows):
        line = []
        for col in range(cols):
            total = 0
            for k in range(inner):
                total += left[row][k] * right[k][col]
            line.append(total)
        out.append(line)
    return out
''',
        },
    },
    "timekit": {
        "summary": "A tiny duration formatter and workday helper.",
        "mode": "call_graph",
        "wrapper": "next_workday",
        "helper": "is_weekend",
        "files": {
            "README.md": README.format(
                name="timekit",
                summary="A tiny duration formatter and workday helper.",
            ),
            "timekit/__init__.py": '''"""Small duration and calendar helpers."""
''',
            "timekit/duration.py": '''"""Duration formatting."""


def format_duration(seconds):
    """Format seconds as '1h 2m 3s', omitting zero leading units."""
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(str(hours) + "h")
    if minutes:
        parts.append(str(minutes) + "m")
    if secs or not parts:
        parts.append(str(secs) + "s")
    return " ".join(parts)
''',
            "timekit/calendar.py": '''"""Weekday arithmetic helpers."""

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def is_weekend(day_index):
    """Return True when the day index is Saturday or Sunday."""
    if day_index == 4:
        return True
    if day_index == 5:
        return True
    return False


def next_workday(day_index, count=1, holidays=()):
    """Return the day index count workdays after day_index, skipping holidays."""
    if count < 0:
        raise ValueError("count must be non-negative")
    current = day_index
    remaining = count
    while remaining > 0:
        current = (current + 1) % 7
        if is_weekend(current) or current in holidays:
            continue
        remaining -= 1
    return current
''',
            "tests/test_duration.py": '''from timekit.duration import format_duration


def test_format_duration_with_hours_minutes_seconds():
    assert format_duration(3661) == "1h 1m 1s"
''',
            "tests/test_calendar.py": '''from timekit.calendar import next_workday


def test_next_workday_skips_the_weekend():
    assert next_workday(4) == 0


def test_two_workdays_from_friday():
    assert next_workday(4, count=2) == 1


def test_next_workday_skips_holidays():
    assert next_workday(0, count=2, holidays=(2,)) == 3


def test_zero_count_returns_start():
    assert next_workday(0, count=0) == 0
''',
        },
        "fixed": {
            "timekit/calendar.py": '''"""Weekday arithmetic helpers."""

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def is_weekend(day_index):
    """Return True when the day index is Saturday or Sunday."""
    if day_index == 5:
        return True
    if day_index == 6:
        return True
    return False


def next_workday(day_index, count=1, holidays=()):
    """Return the day index count workdays after day_index, skipping holidays."""
    if count < 0:
        raise ValueError("count must be non-negative")
    current = day_index
    remaining = count
    while remaining > 0:
        current = (current + 1) % 7
        if is_weekend(current) or current in holidays:
            continue
        remaining -= 1
    return current
''',
        },
    },
}

BUGS = {
    "queuekit": (
        "`rank` starts at -1 and decrements as it scans low-to-high, so low "
        "priority gets the largest score and `TaskQueue.pop_next` serves the "
        "wrong task. Fix: start at 0 and increment."
    ),
    "matrixkit": (
        "`matmul` hoists the accumulator outside every loop, so each output "
        "cell keeps adding the previous cells. Fix: reset the total per cell."
    ),
    "timekit": (
        "`is_weekend` marks Friday and Saturday as the weekend instead of "
        "Saturday and Sunday, so `next_workday` returns the wrong day. Fix: "
        "check indexes 5 and 6."
    ),
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(V57).as_posix()


def bundle_sha(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=rel):
        digest.update(rel(path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def module_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
    return names


FAILED_RE = re.compile(r"^FAILED\s+(\S+)", re.MULTILINE)


def run_pytest(repo: Path) -> dict:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-rf",
         "-p", "no:cacheprovider"],
        cwd=repo, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120, env=env)
    output = (proc.stdout or "") + (proc.stderr or "")
    lines = output.strip().splitlines()
    return {
        "exit_code": proc.returncode,
        "tail": lines[-1] if lines else "",
        "failed_tests": [item.replace("\\", "/")
                         for item in FAILED_RE.findall(output)],
        "output": output,
    }


def passed_count(output: str) -> int:
    match = re.search(r"(\d+) passed", output)
    return int(match.group(1)) if match else 0


def prior_names() -> set[str]:
    names: set[str] = set()
    for version in PRIOR_VERSIONS:
        root = ROOT / "data" / f"terminal_tool_{version}"
        if not root.is_dir():
            continue
        manifests = [root / "manifest.json"]
        attempts = root / "attempts"
        if attempts.is_dir():
            manifests.extend(attempts.glob("*/manifest.json"))
        for path in manifests:
            if not path.is_file():
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            tasks = payload.get("tasks")
            if isinstance(tasks, dict):
                for value in tasks.values():
                    if isinstance(value, list):
                        names.update(str(item) for item in value
                                     if isinstance(item, str))
            freshness = payload.get("freshness")
            if isinstance(freshness, dict):
                names.update(str(item) for item in
                             freshness.get("prior_task_names", []))
        for sub in ("tasks", "holdout"):
            folder = root / sub
            if folder.is_dir():
                names.update(path.name for path in folder.iterdir()
                             if path.is_dir())
        for sub in ("repos",):
            folder = root / sub
            if folder.is_dir():
                names.update(path.name for path in folder.iterdir()
                             if path.is_dir())
        validation = root / "validation_tasks" / "validation.jsonl"
        if validation.is_file():
            names.update(row["task"] for row in
                         (json.loads(line) for line in
                          validation.read_text(encoding="utf-8").splitlines()
                          if line.strip()))
    return names


def localization(task: dict) -> dict:
    if task["mode"] == "call_graph":
        return {"type": "call_graph", "wrapper": task["wrapper"],
                "helper": task["helper"]}
    return {"type": "simple", "buggy_function": task["buggy_function"]}


def main() -> int:
    clashes = sorted(set(TASKS) & prior_names())
    if clashes:
        raise SystemExit(f"repo names already used: {clashes}")

    V57.mkdir(parents=True, exist_ok=True)
    for path in (REPOS, FIXED):
        if path.exists():
            shutil.rmtree(path)
    REPOS.mkdir(parents=True)
    FIXED.mkdir(parents=True)

    verification = {"all_ok": True, "repos": []}
    for name, task in TASKS.items():
        repo_dir = REPOS / name
        for path, text in task["files"].items():
            write_text(repo_dir / path, text)

        original = run_pytest(repo_dir)
        fixed_dir = FIXED / name
        for path, text in task["fixed"].items():
            write_text(fixed_dir / path, text)

        imports_ok = all(
            module_imports(repo_dir / path) == module_imports(fixed_dir / path)
            for path in task["fixed"])

        work = Path(tempfile.mkdtemp(prefix=f"v57_{name}_"))
        try:
            patched = work / name
            shutil.copytree(repo_dir, patched)
            for path in task["fixed"]:
                shutil.copyfile(fixed_dir / path, patched / path)
            fixed_run = run_pytest(patched)
        finally:
            shutil.rmtree(work, ignore_errors=True)

        total_tests = passed_count(original["output"]) + len(original["failed_tests"])
        failures = len(original["failed_tests"])
        loc = localization(task)
        if loc["type"] == "call_graph":
            helper = loc["helper"]
            naming_ok = all(helper not in node for node in original["failed_tests"])
        else:
            naming_ok = any(loc["buggy_function"] in node
                            for node in original["failed_tests"])
        ok = (original["exit_code"] == 1
              and 2 <= failures <= 3
              and 4 <= total_tests <= 6
              and fixed_run["exit_code"] == 0
              and not fixed_run["failed_tests"]
              and naming_ok
              and imports_ok)
        verification["all_ok"] &= ok

        tree = sorted(task["files"])
        hashes = {path: sha256(repo_dir / path) for path in task["files"]}
        fixed_hashes = {path: sha256(fixed_dir / path)
                        for path in task["fixed"]}
        verification["repos"].append({
            "repo": name,
            "tests": total_tests,
            "localization": loc,
            "tree": tree,
            "changed_modules": sorted(task["fixed"]),
            "imports_unchanged": imports_ok,
            "bug": BUGS[name],
            "original": {"exit_code": original["exit_code"],
                         "tail": original["tail"],
                         "failed_tests": original["failed_tests"]},
            "fixed": {"exit_code": fixed_run["exit_code"],
                      "tail": fixed_run["tail"],
                      "failed_tests": fixed_run["failed_tests"]},
            "hashes": {"files": hashes, "fixed": fixed_hashes},
            "ok": ok,
        })
        print(f"{name}: tests={total_tests} failures={failures} "
              f"mode={loc['type']} naming_ok={naming_ok} "
              f"imports_ok={imports_ok} orig={original['tail']!r} "
              f"fixed={fixed_run['tail']!r} ok={ok}", flush=True)

    repo_files = sorted(p for p in REPOS.rglob("*") if p.is_file())
    fixed_files = sorted(p for p in FIXED.rglob("*") if p.is_file())
    task_bundle = bundle_sha(repo_files)
    verification["task_bundle_sha256"] = task_bundle
    verification["repo_file_count"] = len(repo_files)
    verification["fixed_file_count"] = len(fixed_files)
    write_text(V57 / "verification.json",
               json.dumps(verification, indent=2) + "\n")

    repo_tree = []
    for name, task in TASKS.items():
        repo_tree.append(f"|   |-- {name}/")
        files = sorted(task["files"])
        for index, path in enumerate(files):
            branch = "`-- " if index == len(files) - 1 else "|-- "
            repo_tree.append(f"|   |   {branch}{path}")

    fixed_tree = []
    for name, task in TASKS.items():
        for path in sorted(task["fixed"]):
            fixed_tree.append(f"|   |-- {name}/{path}")

    plan = [
        "# v57 repo-level retry-formatter holdout",
        "",
        "Status: tasks and local verification are frozen. No GPU, no model",
        "runs, no training, no commit, and no Terminal-Bench data read or",
        "used. These repos are evaluation inputs for a repo-repair formatter",
        "with per-candidate retries, not training data.",
        "",
        "## Layout",
        "",
        "```",
        "data/terminal_tool_v57/",
        "|-- repos/",
        *repo_tree,
        "|-- fixed/",
        *fixed_tree,
        "|-- verification.json",
        "`-- PLAN.md",
        "```",
        "",
        "Every repo is standard-library only and importable from its root.",
        "Run the tests from the repo directory:",
        "",
        "```",
        "cd data/terminal_tool_v57/repos/<repo>",
        "python -m pytest -q",
        "```",
        "",
        "## Localization map",
        "",
        "| repo | mode | wrapper | helper | helper in failing test names? |",
        "|---|---|---|---|---|",
        "| `queuekit` | call graph | `TaskQueue.pop_next` | `rank` | no |",
        "| `timekit` | call graph | `next_workday` | `is_weekend` | no |",
        "| `matrixkit` | simple | `matmul` | - | yes (`matmul`) |",
        "",
        "## Bugs",
        "",
    ]
    for name in TASKS:
        plan += [f"- `{name}`: {BUGS[name]}"]
    plan += [
        "",
        "## Verification",
        "",
        "| repo | tests | original | fixed |",
        "|---|---:|---|---|",
    ]
    for entry in verification["repos"]:
        plan.append(
            f"| `{entry['repo']}` | {entry['tests']} | "
            f"`{entry['original']['tail']}` (exit "
            f"{entry['original']['exit_code']}) | "
            f"`{entry['fixed']['tail']}` (exit "
            f"{entry['fixed']['exit_code']}) |")
    plan += ["", "### Failing node ids", ""]
    for entry in verification["repos"]:
        plan.append(f"- `{entry['repo']}`: "
                    + ", ".join(f"`{node}`"
                                for node in entry["original"]["failed_tests"]))
    plan += [
        "",
        "- original: `python -m pytest -q` -> exit 1, 2-3 failing tests",
        "- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0",
        "- each fix rewrites one function body and leaves module-level imports",
        "  unchanged",
        "- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in",
        "  `repos/`, sorted by path relative to `data/terminal_tool_v57`",
        f"- bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v57/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "",
    ]
    write_text(V57 / "PLAN.md", "\n".join(plan))

    print(json.dumps({
        "repos": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V57 / "verification.json"),
        "plan": rel(V57 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
