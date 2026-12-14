"""Build and verify the three v56 repo-level call-graph tasks.

Each repo is standard-library only, importable from its own root, and has one
real multi-line logic bug in a single module. Two repos are call-graph cases:
the failing test calls a wrapper, and the bug lives in a helper one level down,
so localization must descend into the helper. The third repo is the simple
case where the test name contains the buggy function.

Local only: no GPU, no model runs, no training, no commit, and no
Terminal-Bench data is read.
"""
from __future__ import annotations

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
V56 = ROOT / "data" / "terminal_tool_v56"
REPOS = V56 / "repos"
FIXED = V56 / "fixed"

README = """# {name}

{summary}

## Run the tests

From this directory:

    python -m pytest -q

No installation is needed. The code uses only the Python standard library;
pytest is the only external test runner.
"""

TASKS = {
    "cachekit": {
        "summary": "A tiny bounded in-memory cache with oldest-entry eviction.",
        "mode": "call_graph",
        "wrapper": "Cache.set",
        "helper": "oldest_key",
        "files": {
            "README.md": README.format(
                name="cachekit",
                summary="A tiny bounded in-memory cache with oldest-entry eviction.",
            ),
            "cachekit/__init__.py": '''"""Small bounded cache example."""
''',
            "cachekit/evict.py": '''"""Eviction helpers for the cache."""


def oldest_key(entries):
    """Return the key with the smallest insertion order, or None if empty."""
    chosen = None
    chosen_order = 0
    for key, (_, order) in entries.items():
        if chosen is None or order > chosen_order:
            chosen = key
    return chosen
''',
            "cachekit/store.py": '''"""Bounded cache built on the eviction helper."""

from cachekit.evict import oldest_key


class Cache:
    """A small insertion-ordered cache with a hard capacity."""

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.entries = {}
        self._order = 0

    def set(self, key, value):
        """Store value, evicting the oldest entry on overflow."""
        if key in self.entries:
            _, order = self.entries[key]
        else:
            self._order += 1
            order = self._order
        self.entries[key] = (value, order)
        while len(self.entries) > self.capacity:
            victim = oldest_key(self.entries)
            del self.entries[victim]

    def get(self, key):
        """Return the stored value, raising KeyError when absent."""
        if key not in self.entries:
            raise KeyError(key)
        return self.entries[key][0]

    def keys(self):
        """Return keys from oldest to newest."""
        return [key for key, _ in
                sorted(self.entries.items(), key=lambda item: item[1][1])]
''',
            "tests/test_store.py": '''import pytest

from cachekit.store import Cache


def test_get_returns_stored_value():
    cache = Cache(3)
    cache.set("alpha", 1)
    assert cache.get("alpha") == 1


def test_missing_key_raises_keyerror():
    cache = Cache(2)
    with pytest.raises(KeyError):
        cache.get("missing")


def test_update_existing_key_keeps_single_entry():
    cache = Cache(2)
    cache.set("alpha", 1)
    cache.set("alpha", 2)
    assert cache.get("alpha") == 2
    assert cache.keys() == ["alpha"]


def test_overflow_evicts_the_first_inserted_entry():
    cache = Cache(2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    assert cache.keys() == ["b", "c"]


def test_overflow_keeps_the_newest_entries():
    cache = Cache(3)
    for key, value in [("a", 1), ("b", 2), ("c", 3), ("d", 4), ("e", 5)]:
        cache.set(key, value)
    assert cache.keys() == ["c", "d", "e"]
''',
        },
        "fixed": {
            "cachekit/evict.py": '''"""Eviction helpers for the cache."""


def oldest_key(entries):
    """Return the key with the smallest insertion order, or None if empty."""
    chosen = None
    chosen_order = 0
    for key, (_, order) in entries.items():
        if chosen is None or order < chosen_order:
            chosen = key
            chosen_order = order
    return chosen
''',
        },
    },
    "csvtool": {
        "summary": "A tiny CSV amount parser and column summer.",
        "mode": "call_graph",
        "wrapper": "sum_column",
        "helper": "parse_amount",
        "files": {
            "README.md": README.format(
                name="csvtool",
                summary="A tiny CSV amount parser and column summer.",
            ),
            "csvtool/__init__.py": '''"""Small CSV parsing and aggregation helpers."""
''',
            "csvtool/parse.py": '''"""Row and amount parsing for simple CSV files."""


def parse_row(line):
    """Split a simple CSV line into stripped fields."""
    return [field.strip() for field in line.split(",")]


def parse_amount(text):
    """Parse a money field like "$1,250" or "(300)" into whole units."""
    cleaned = text.strip()
    if cleaned.startswith("("):
        cleaned = cleaned[1:]
    if cleaned.endswith(")"):
        cleaned = cleaned[:-1]
    cleaned = cleaned.replace("$", "").replace(",", "")
    return int(cleaned)
''',
            "csvtool/aggregate.py": '''"""Column aggregation over simple CSV lines."""

from csvtool.parse import parse_amount, parse_row


def sum_column(lines, column):
    """Sum a named amount column, using the first line as the header."""
    if not lines:
        return 0
    header = parse_row(lines[0])
    if column not in header:
        raise KeyError(column)
    index = header.index(column)
    total = 0
    for line in lines[1:]:
        fields = parse_row(line)
        total += parse_amount(fields[index])
    return total
''',
            "tests/test_aggregate.py": '''import pytest

from csvtool.aggregate import sum_column


def test_total_of_positive_amounts():
    lines = ["name,amount", "a,$10", "b,32"]
    assert sum_column(lines, "amount") == 42


def test_total_handles_parenthesized_credits():
    lines = ["name,amount", "a,100", "b,(250)", "c,50"]
    assert sum_column(lines, "amount") == -100


def test_negative_amounts_reduce_the_total():
    lines = ["item,amount", "a,(40)", "b,10"]
    assert sum_column(lines, "amount") == -30


def test_missing_column_raises_keyerror():
    lines = ["name,amount", "a,10"]
    with pytest.raises(KeyError):
        sum_column(lines, "total")
''',
        },
        "fixed": {
            "csvtool/parse.py": '''"""Row and amount parsing for simple CSV files."""


def parse_row(line):
    """Split a simple CSV line into stripped fields."""
    return [field.strip() for field in line.split(",")]


def parse_amount(text):
    """Parse a money field like "$1,250" or "(300)" into whole units."""
    cleaned = text.strip()
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    if negative:
        cleaned = cleaned[1:-1]
    cleaned = cleaned.replace("$", "").replace(",", "")
    value = int(cleaned)
    return -value if negative else value
''',
        },
    },
    "pathfinder": {
        "summary": "A tiny directed weighted graph with route helpers.",
        "mode": "simple",
        "buggy_function": "cheapest_direct",
        "files": {
            "README.md": README.format(
                name="pathfinder",
                summary="A tiny directed weighted graph with route helpers.",
            ),
            "pathfinder/__init__.py": '''"""Small weighted-path example."""
''',
            "pathfinder/graph.py": '''"""Directed weighted graph."""


class Graph:
    """Adjacency lists of (target, weight) pairs."""

    def __init__(self):
        self._edges = {}

    def add_edge(self, source, target, weight):
        """Add a directed edge, rejecting negative weights."""
        if weight < 0:
            raise ValueError("weight must be non-negative")
        self._edges.setdefault(source, []).append((target, weight))
        self._edges.setdefault(target, [])

    def neighbors(self, node):
        """Return the outgoing (target, weight) pairs for node."""
        return list(self._edges.get(node, []))
''',
            "pathfinder/routes.py": '''"""Route cost helpers for a weighted graph."""


def route_cost(graph, path):
    """Return the total cost of a path, raising ValueError if an edge is missing."""
    if len(path) < 2:
        return 0
    total = 0
    for index in range(len(path) - 1):
        current = path[index]
        nxt = path[index + 1]
        for target, weight in graph.neighbors(current):
            if target == nxt:
                total += weight
                break
        else:
            raise ValueError("no edge")
    return total


def cheapest_direct(graph, start, goal):
    """Return the cheapest direct edge weight from start to goal, or None."""
    best = 0
    for target, weight in graph.neighbors(start):
        if target != goal:
            continue
        if weight > best:
            best = weight
    return best
''',
            "tests/test_routes.py": '''import pytest

from pathfinder.graph import Graph
from pathfinder.routes import cheapest_direct, route_cost


def test_add_edge_rejects_negative_weight():
    graph = Graph()
    with pytest.raises(ValueError):
        graph.add_edge("a", "b", -1)


def test_route_cost_sums_each_leg():
    graph = Graph()
    graph.add_edge("a", "b", 2)
    graph.add_edge("b", "c", 3)
    assert route_cost(graph, ["a", "b", "c"]) == 5


def test_cheapest_direct_picks_minimum_weight():
    graph = Graph()
    graph.add_edge("a", "b", 7)
    graph.add_edge("a", "b", 3)
    graph.add_edge("a", "b", 5)
    assert cheapest_direct(graph, "a", "b") == 3


def test_cheapest_direct_returns_none_without_edge():
    graph = Graph()
    graph.add_edge("a", "c", 2)
    assert cheapest_direct(graph, "a", "b") is None
''',
        },
        "fixed": {
            "pathfinder/routes.py": '''"""Route cost helpers for a weighted graph."""


def route_cost(graph, path):
    """Return the total cost of a path, raising ValueError if an edge is missing."""
    if len(path) < 2:
        return 0
    total = 0
    for index in range(len(path) - 1):
        current = path[index]
        nxt = path[index + 1]
        for target, weight in graph.neighbors(current):
            if target == nxt:
                total += weight
                break
        else:
            raise ValueError("no edge")
    return total


def cheapest_direct(graph, start, goal):
    """Return the cheapest direct edge weight from start to goal, or None."""
    best = None
    for target, weight in graph.neighbors(start):
        if target != goal:
            continue
        if best is None or weight < best:
            best = weight
    return best
''',
        },
    },
}

BUGS = {
    "cachekit": (
        "`oldest_key` never records the best order it has seen and compares "
        "with `>`, so it returns the newest key instead of the oldest. "
        "`Cache.set` then evicts the wrong entry on overflow. Fix: compare "
        "with `<` and update `chosen_order`."
    ),
    "csvtool": (
        "`parse_amount` strips parentheses without remembering the sign, so "
        "`(250)` becomes +250 and credits inflate totals. Fix: detect a "
        "fully parenthesized field, strip both ends, and negate the value."
    ),
    "pathfinder": (
        "`cheapest_direct` starts `best` at 0, keeps the largest weight, and "
        "returns 0 when no direct edge exists. Fix: start at None and keep "
        "the smallest weight."
    ),
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(V56).as_posix()


def bundle_sha(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=rel):
        digest.update(rel(path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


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


def localization(task: dict) -> dict:
    if task["mode"] == "call_graph":
        return {"type": "call_graph", "wrapper": task["wrapper"],
                "helper": task["helper"]}
    return {"type": "simple", "buggy_function": task["buggy_function"]}


def main() -> int:
    V56.mkdir(parents=True, exist_ok=True)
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

        work = Path(tempfile.mkdtemp(prefix=f"v56_{name}_"))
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
              and naming_ok)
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
              f"orig={original['tail']!r} fixed={fixed_run['tail']!r} ok={ok}",
              flush=True)

    repo_files = sorted(p for p in REPOS.rglob("*") if p.is_file())
    fixed_files = sorted(p for p in FIXED.rglob("*") if p.is_file())
    task_bundle = bundle_sha(repo_files)
    verification["task_bundle_sha256"] = task_bundle
    verification["repo_file_count"] = len(repo_files)
    verification["fixed_file_count"] = len(fixed_files)
    write_text(V56 / "verification.json",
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
        "# v56 repo-level call-graph holdout",
        "",
        "Status: tasks and local verification are frozen. No GPU, no model",
        "runs, no training, no commit, and no Terminal-Bench data read or",
        "used. These repos are evaluation inputs for a repo-repair formatter,",
        "not training data.",
        "",
        "## Layout",
        "",
        "```",
        "data/terminal_tool_v56/",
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
        "cd data/terminal_tool_v56/repos/<repo>",
        "python -m pytest -q",
        "```",
        "",
        "## Localization map",
        "",
        "| repo | mode | wrapper | helper | test name contains helper? |",
        "|---|---|---|---|---|",
        "| `cachekit` | call graph | `Cache.set` | `oldest_key` | no |",
        "| `csvtool` | call graph | `sum_column` | `parse_amount` | no |",
        "| `pathfinder` | simple | `cheapest_direct` | - | yes (`cheapest_direct`) |",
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
        "- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in",
        "  `repos/`, sorted by path relative to `data/terminal_tool_v56`",
        f"- bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v56/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "",
    ]
    write_text(V56 / "PLAN.md", "\n".join(plan))

    print(json.dumps({
        "repos": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V56 / "verification.json"),
        "plan": rel(V56 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
