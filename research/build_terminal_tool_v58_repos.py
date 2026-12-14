"""Build and verify the six v58 multi-module repo tasks.

Four localization modes are mixed across the bundle:
  simple        - failing test names contain the buggy function
  call_graph    - failing test calls a wrapper; the bug is in its helper
  method_helper - failing test calls a class method; the bug is in a top-level
                  helper called by that method
  traceback     - failing names name neither the buggy function nor a helper;
                  localization needs the traceback

Every fix rewrites one function body and leaves module-level imports unchanged.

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
V58 = ROOT / "data" / "terminal_tool_v58"
REPOS = V58 / "repos"
FIXED = V58 / "fixed"
PRIOR_VERSIONS = tuple(f"v{number}" for number in range(33, 58))

README = """# {name}

{summary}

## Run the tests

From this directory:

    python -m pytest -q

No installation is needed. The code uses only the Python standard library;
pytest is the only external test runner.
"""

TASKS = {
    "slotplan": {
        "summary": "Interval scheduling over minute ranges.",
        "mode": "simple",
        "buggy_function": "max_non_overlapping",
        "files": {
            "README.md": README.format(
                name="slotplan", summary="Interval scheduling over minute ranges."),
            "slotplan/__init__.py": '''"""Small interval-scheduling example."""
''',
            "slotplan/intervals.py": '''"""Parsing and ordering of minute intervals."""


def parse_interval(text):
    """Parse 'HH:MM-HH:MM' into a (start, end) minute pair."""
    start_text, end_text = text.split("-")
    start_hour, start_minute = start_text.split(":")
    end_hour, end_minute = end_text.split(":")
    start = int(start_hour) * 60 + int(start_minute)
    end = int(end_hour) * 60 + int(end_minute)
    if end <= start:
        raise ValueError("end must be after start")
    return start, end


def sort_by_start(intervals):
    """Return intervals sorted by start time."""
    return sorted(intervals, key=lambda pair: pair[0])
''',
            "slotplan/planner.py": '''"""Greedy interval scheduling."""


def max_non_overlapping(intervals):
    """Return the maximum number of mutually non-overlapping intervals."""
    ordered = sorted(intervals, key=lambda pair: pair[0])
    count = 0
    previous_start = -1
    for start, end in ordered:
        if start >= previous_start + 1:
            count += 1
            previous_start = start
    return count
''',
            "slotplan/summary.py": '''"""Small interval summaries."""


def busy_minutes(intervals):
    """Return the total number of minutes covered by the intervals."""
    return sum(end - start for start, end in intervals)
''',
            "tests/test_intervals.py": '''from slotplan.intervals import parse_interval, sort_by_start


def test_parse_interval_to_minutes():
    assert parse_interval("09:00-10:30") == (540, 630)


def test_sort_by_start_orders_intervals():
    assert sort_by_start([(90, 120), (30, 60)]) == [(30, 60), (90, 120)]
''',
            "tests/test_planner.py": '''from slotplan.planner import max_non_overlapping


def test_max_non_overlapping_prefers_finish_order():
    intervals = [(1, 4), (2, 5), (5, 7)]
    assert max_non_overlapping(intervals) == 2


def test_max_non_overlapping_rejects_dense_overlap():
    intervals = [(1, 3), (2, 4), (3, 5)]
    assert max_non_overlapping(intervals) == 2


def test_max_non_overlapping_allows_touching_intervals():
    intervals = [(1, 2), (2, 3), (3, 4)]
    assert max_non_overlapping(intervals) == 3
''',
            "tests/test_summary.py": '''from slotplan.summary import busy_minutes


def test_busy_minutes_sums_durations():
    assert busy_minutes([(60, 90), (120, 150)]) == 60
''',
        },
        "fixed": {
            "slotplan/planner.py": '''"""Greedy interval scheduling."""


def max_non_overlapping(intervals):
    """Return the maximum number of mutually non-overlapping intervals."""
    ordered = sorted(intervals, key=lambda pair: pair[1])
    count = 0
    last_end = None
    for start, end in ordered:
        if last_end is None or start >= last_end:
            count += 1
            last_end = end
    return count
''',
        },
    },
    "semvercmp": {
        "summary": "Semantic-version parsing, comparison and sorting.",
        "mode": "simple",
        "buggy_function": "compare_versions",
        "files": {
            "README.md": README.format(
                name="semvercmp",
                summary="Semantic-version parsing, comparison and sorting."),
            "semvercmp/__init__.py": '''"""Small semantic-version example."""
''',
            "semvercmp/parse.py": '''"""Version string parsing."""


def parse_version(text):
    """Parse 'X.Y.Z' into three integers."""
    parts = text.strip().split(".")
    if len(parts) != 3:
        raise ValueError("expected X.Y.Z")
    return tuple(int(part) for part in parts)
''',
            "semvercmp/compare.py": '''"""Version comparison."""

from semvercmp.parse import parse_version


def compare_versions(left, right):
    """Return -1, 0 or 1 comparing semantic versions."""
    left_parts = parse_version(left)
    right_parts = parse_version(right)
    result = 0
    for left_part, right_part in zip(left_parts, right_parts):
        if left_part < right_part:
            result = -1
        elif left_part > right_part:
            result = 1
    return result
''',
            "semvercmp/ranges.py": '''"""Minimum-version range checks."""

from semvercmp.compare import compare_versions


def satisfies(version, minimum):
    """Return True when version is at least minimum."""
    return compare_versions(version, minimum) >= 0
''',
            "semvercmp/sorting.py": '''"""Version sorting."""

from semvercmp.parse import parse_version


def sort_versions(versions):
    """Return version strings sorted ascending."""
    return sorted(versions, key=parse_version)
''',
            "tests/test_compare.py": '''from semvercmp.compare import compare_versions


def test_compare_versions_major_wins():
    assert compare_versions("2.0.0", "1.9.9") == 1


def test_compare_versions_minor_beats_patch():
    assert compare_versions("1.5.0", "1.4.9") == 1


def test_compare_versions_equal():
    assert compare_versions("1.2.3", "1.2.3") == 0
''',
            "tests/test_versions.py": '''from semvercmp.ranges import satisfies
from semvercmp.sorting import sort_versions


def test_sort_versions_ascending():
    versions = ["1.2.0", "1.10.0", "1.2.1"]
    assert sort_versions(versions) == ["1.2.0", "1.2.1", "1.10.0"]


def test_satisfies_minimum():
    assert satisfies("1.4.2", "1.4.0") is True
''',
        },
        "fixed": {
            "semvercmp/compare.py": '''"""Version comparison."""

from semvercmp.parse import parse_version


def compare_versions(left, right):
    """Return -1, 0 or 1 comparing semantic versions."""
    left_parts = parse_version(left)
    right_parts = parse_version(right)
    for left_part, right_part in zip(left_parts, right_parts):
        if left_part < right_part:
            return -1
        if left_part > right_part:
            return 1
    return 0
''',
        },
    },
    "ringlog": {
        "summary": "A fixed-capacity ring buffer with replay helpers.",
        "mode": "call_graph",
        "wrapper": "RingBuffer.push",
        "helper": "advance",
        "files": {
            "README.md": README.format(
                name="ringlog",
                summary="A fixed-capacity ring buffer with replay helpers."),
            "ringlog/__init__.py": '''"""Small ring-buffer example."""
''',
            "ringlog/index.py": '''"""Ring index arithmetic."""


def advance(head, capacity):
    """Return the next slot, wrapping back to zero at capacity."""
    position = head + 1
    if position > capacity:
        position = 1
    return position
''',
            "ringlog/buffer.py": '''"""Ring buffer built on the index helper."""

from ringlog.index import advance


class RingBuffer:
    """A fixed-capacity buffer that overwrites the oldest item."""

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._data = [None] * capacity
        self._items = []
        self._head = 0

    def push(self, item):
        """Append item, overwriting the oldest entry when full."""
        self._data[self._head] = item
        self._items.append(item)
        self._head = advance(self._head, self.capacity)
        if len(self._items) > self.capacity:
            self._items.pop(0)

    def to_list(self):
        """Return current items from oldest to newest."""
        return list(self._items)

    def __len__(self):
        return len(self._items)
''',
            "ringlog/stats.py": '''"""Ring buffer statistics."""


def occupancy(buffer):
    """Return how many items the buffer currently holds."""
    return len(buffer)
''',
            "ringlog/replay.py": '''"""Replay helpers for the ring buffer."""


def tail(buffer, count):
    """Return the newest count items, oldest first."""
    items = buffer.to_list()
    if count <= 0:
        return []
    return items[-count:]
''',
            "tests/test_buffer.py": '''import pytest

from ringlog.buffer import RingBuffer


def test_push_and_to_list_keep_order():
    buffer = RingBuffer(3)
    buffer.push("a")
    buffer.push("b")
    assert buffer.to_list() == ["a", "b"]


def test_capacity_must_be_positive():
    with pytest.raises(ValueError):
        RingBuffer(0)


def test_overflow_keeps_newest_items():
    buffer = RingBuffer(3)
    for item in ["a", "b", "c", "d"]:
        buffer.push(item)
    assert buffer.to_list() == ["b", "c", "d"]


def test_occupancy_after_overflow():
    buffer = RingBuffer(2)
    for item in ["a", "b", "c"]:
        buffer.push(item)
    assert len(buffer) == 2
''',
            "tests/test_replay.py": '''from ringlog.buffer import RingBuffer
from ringlog.replay import tail
from ringlog.stats import occupancy


def test_tail_returns_newest_items():
    buffer = RingBuffer(3)
    for item in ["a", "b", "c"]:
        buffer.push(item)
    assert tail(buffer, 2) == ["b", "c"]


def test_occupancy_matches_item_count():
    buffer = RingBuffer(2)
    buffer.push("a")
    buffer.push("b")
    assert occupancy(buffer) == 2
''',
        },
        "fixed": {
            "ringlog/index.py": '''"""Ring index arithmetic."""


def advance(head, capacity):
    """Return the next slot, wrapping back to zero at capacity."""
    position = head + 1
    if position >= capacity:
        position = 0
    return position
''',
        },
    },
    "jsonptr": {
        "summary": "JSON Pointer parsing and document resolution.",
        "mode": "call_graph",
        "wrapper": "Document.resolve",
        "helper": "parse_pointer",
        "files": {
            "README.md": README.format(
                name="jsonptr",
                summary="JSON Pointer parsing and document resolution."),
            "jsonptr/__init__.py": '''"""Small JSON Pointer example."""
''',
            "jsonptr/errors.py": '''"""JSON Pointer errors."""


class PointerError(ValueError):
    """Raised when a JSON pointer is invalid."""
''',
            "jsonptr/pointer.py": '''"""JSON Pointer token parsing."""

from jsonptr.errors import PointerError


def parse_pointer(pointer):
    """Split a JSON pointer into unescaped tokens."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PointerError("pointer must start with /")
    tokens = []
    for token in pointer.split("/")[1:]:
        tokens.append(token)
    if tokens:
        tokens[-1] = tokens[-1].replace("~1", "/")
        tokens[-1] = tokens[-1].replace("~0", "~")
    return tokens
''',
            "jsonptr/walk.py": '''"""Walk pointer tokens through nested values."""


def walk(value, tokens):
    """Follow pointer tokens through nested lists and dicts."""
    current = value
    for token in tokens:
        if isinstance(current, list):
            current = current[int(token)]
        else:
            current = current[token]
    return current
''',
            "jsonptr/document.py": '''"""Document wrapper for JSON Pointer resolution."""

from jsonptr.pointer import parse_pointer
from jsonptr.walk import walk


class Document:
    """A nested value that can be queried with JSON Pointers."""

    def __init__(self, value):
        self.value = value

    def resolve(self, pointer):
        """Resolve a JSON pointer against the document."""
        return walk(self.value, parse_pointer(pointer))
''',
            "tests/test_document.py": '''from jsonptr.document import Document


def test_resolve_nested_object_path():
    document = Document({"a": {"b": 5}})
    assert document.resolve("/a/b") == 5


def test_resolve_array_index():
    document = Document({"items": [{"id": 1}]})
    assert document.resolve("/items/0/id") == 1


def test_resolve_reads_escaped_slash_key():
    document = Document({"a/b": {"x": 7}})
    assert document.resolve("/a~1b/x") == 7


def test_resolve_reads_escaped_tilde_key():
    document = Document({"m~n": {"flag": True}})
    assert document.resolve("/m~0n/flag") is True


def test_resolve_empty_pointer_returns_document():
    value = {"a": 1}
    document = Document(value)
    assert document.resolve("") is value
''',
        },
        "fixed": {
            "jsonptr/pointer.py": '''"""JSON Pointer token parsing."""

from jsonptr.errors import PointerError


def parse_pointer(pointer):
    """Split a JSON pointer into unescaped tokens."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PointerError("pointer must start with /")
    tokens = []
    for token in pointer.split("/")[1:]:
        tokens.append(token.replace("~1", "/").replace("~0", "~"))
    return tokens
''',
        },
    },
    "ratelimit": {
        "summary": "A token-bucket rate limiter.",
        "mode": "method_helper",
        "method": "TokenBucket.allow",
        "helper": "refill_tokens",
        "files": {
            "README.md": README.format(
                name="ratelimit", summary="A token-bucket rate limiter."),
            "ratelimit/__init__.py": '''"""Small token-bucket example."""
''',
            "ratelimit/errors.py": '''"""Rate limiter errors."""


class RateLimitError(ValueError):
    """Raised for invalid limiter configuration."""
''',
            "ratelimit/policy.py": '''"""Token refill policy."""


def refill_tokens(tokens, elapsed, rate, capacity):
    """Return tokens after elapsed seconds at rate tokens/second, capped."""
    added = elapsed * rate
    if added > rate:
        added = rate
    return min(tokens + added, capacity)
''',
            "ratelimit/clock.py": '''"""A manual clock for deterministic limiter tests."""


class ManualClock:
    """A clock that only moves when advanced."""

    def __init__(self, now=0.0):
        self.now = now

    def advance(self, seconds):
        """Move the clock forward and return the new time."""
        self.now += seconds
        return self.now
''',
            "ratelimit/bucket.py": '''"""Token bucket built on the refill policy."""

from ratelimit.policy import refill_tokens


class TokenBucket:
    """A token bucket that refills at a fixed rate."""

    def __init__(self, capacity, rate, tokens=None):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if rate <= 0:
            raise ValueError("rate must be positive")
        self.capacity = capacity
        self.rate = rate
        self.tokens = capacity if tokens is None else tokens
        self._last = 0.0

    def allow(self, cost=1, now=0.0):
        """Refill to now, then take cost tokens when available."""
        elapsed = now - self._last
        self.tokens = refill_tokens(self.tokens, elapsed, self.rate,
                                    self.capacity)
        self._last = now
        if cost <= self.tokens:
            self.tokens -= cost
            return True
        return False
''',
            "tests/test_bucket.py": '''import pytest

from ratelimit.bucket import TokenBucket


def test_allow_refills_over_time():
    bucket = TokenBucket(capacity=5, rate=1, tokens=0)
    assert bucket.allow(cost=2, now=3.0) is True


def test_allow_caps_refill_at_capacity():
    bucket = TokenBucket(capacity=5, rate=2, tokens=0)
    assert bucket.allow(cost=5, now=10.0) is True


def test_allow_rejects_when_empty():
    bucket = TokenBucket(capacity=5, rate=1, tokens=0)
    assert bucket.allow(cost=1, now=0.0) is False


def test_spending_reduces_tokens():
    bucket = TokenBucket(capacity=5, rate=1, tokens=5)
    assert bucket.allow(cost=2, now=0.0) is True
    assert bucket.allow(cost=2, now=0.0) is True
    assert bucket.tokens == 1


def test_invalid_capacity_rejected():
    with pytest.raises(ValueError):
        TokenBucket(capacity=0, rate=1)
''',
        },
        "fixed": {
            "ratelimit/policy.py": '''"""Token refill policy."""


def refill_tokens(tokens, elapsed, rate, capacity):
    """Return tokens after elapsed seconds at rate tokens/second, capped."""
    added = elapsed * rate
    if added > capacity:
        added = capacity
    return min(tokens + added, capacity)
''',
        },
    },
    "depsolve": {
        "summary": "A dependency graph and install-order resolver.",
        "mode": "traceback",
        "buggy_function": "install_order",
        "files": {
            "README.md": README.format(
                name="depsolve",
                summary="A dependency graph and install-order resolver."),
            "depsolve/__init__.py": '''"""Small dependency-resolution example."""
''',
            "depsolve/errors.py": '''"""Dependency resolver errors."""


class CycleError(ValueError):
    """Raised when the dependency graph contains a cycle."""
''',
            "depsolve/graph.py": '''"""Directed dependency graph."""


class DependencyGraph:
    """Nodes and before/after dependency edges."""

    def __init__(self):
        self._edges = {}

    def add_node(self, node):
        """Register a node with no dependents yet."""
        self._edges.setdefault(node, set())

    def add_dependency(self, before, after):
        """Record that before must come before after."""
        self.add_node(before)
        self.add_node(after)
        self._edges[before].add(after)

    def nodes(self):
        """Return all registered nodes."""
        return list(self._edges)

    def dependents(self, node):
        """Return the sorted nodes that depend on node."""
        return sorted(self._edges.get(node, ()))
''',
            "depsolve/resolve.py": '''"""Kahn-style install ordering."""

from depsolve.errors import CycleError


def install_order(graph):
    """Return a dependency-first order, raising CycleError on a cycle."""
    indegree = {node: 0 for node in graph.nodes()}
    for before in graph.nodes():
        for after in graph.dependents(before):
            indegree[before] += 1
    ready = [node for node, count in indegree.items() if count == 0]
    order = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for after in graph.dependents(node):
            indegree[after] -= 1
            if indegree[after] == 0:
                ready.append(after)
    if len(order) != len(indegree):
        raise CycleError("cycle detected")
    return order
''',
            "depsolve/format.py": '''"""Formatting helpers for install orders."""


def format_order(order):
    """Render an install order as 'a -> b -> c'."""
    return " -> ".join(order)
''',
            "tests/test_resolve.py": '''import pytest

from depsolve.errors import CycleError
from depsolve.graph import DependencyGraph
from depsolve.resolve import install_order


def test_dependencies_come_before_dependents():
    graph = DependencyGraph()
    graph.add_dependency("a", "b")
    graph.add_dependency("a", "c")
    graph.add_dependency("b", "d")
    graph.add_dependency("c", "d")
    assert install_order(graph) == ["a", "b", "c", "d"]


def test_independent_nodes_are_sorted():
    graph = DependencyGraph()
    graph.add_dependency("b", "c")
    graph.add_dependency("a", "c")
    assert install_order(graph) == ["a", "b", "c"]


def test_cycle_is_rejected():
    graph = DependencyGraph()
    graph.add_dependency("a", "b")
    graph.add_dependency("b", "a")
    with pytest.raises(CycleError):
        install_order(graph)


def test_empty_graph_returns_empty():
    assert install_order(DependencyGraph()) == []


def test_single_node_graph():
    graph = DependencyGraph()
    graph.add_node("a")
    assert install_order(graph) == ["a"]
''',
            "tests/test_format.py": '''from depsolve.format import format_order


def test_format_order_joins_names():
    assert format_order(["a", "b", "c"]) == "a -> b -> c"
''',
        },
        "fixed": {
            "depsolve/resolve.py": '''"""Kahn-style install ordering."""

from depsolve.errors import CycleError


def install_order(graph):
    """Return a dependency-first order, raising CycleError on a cycle."""
    indegree = {node: 0 for node in graph.nodes()}
    for before in graph.nodes():
        for after in graph.dependents(before):
            indegree[after] += 1
    ready = sorted(node for node, count in indegree.items() if count == 0)
    order = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for after in graph.dependents(node):
            indegree[after] -= 1
            if indegree[after] == 0:
                ready.append(after)
                ready.sort()
    if len(order) != len(indegree):
        raise CycleError("cycle detected")
    return order
''',
        },
    },
}

BUGS = {
    "slotplan": (
        "`max_non_overlapping` sorts by start and advances a start-based "
        "pointer, so it counts overlapping intervals as compatible. Fix: sort "
        "by end and keep the last selected end."
    ),
    "semvercmp": (
        "`compare_versions` overwrites one result variable for every "
        "component, so only the patch component decides. Fix: return at the "
        "first differing component."
    ),
    "ringlog": (
        "`advance` uses `>` and resets to 1, so the head index reaches "
        "capacity and `RingBuffer.push` writes past the end. Fix: use `>=` "
        "and reset to 0."
    ),
    "jsonptr": (
        "`parse_pointer` unescapes only the last token, so escaped keys "
        "earlier in the pointer raise KeyError. Fix: unescape every token."
    ),
    "ratelimit": (
        "`refill_tokens` caps added tokens at the rate instead of the "
        "capacity, so long waits refill only one second's worth. Fix: cap at "
        "capacity."
    ),
    "depsolve": (
        "`install_order` increments the indegree of the dependency instead of "
        "the dependent and never sorts newly ready nodes, so valid graphs look "
        "cyclic. Fix: count incoming edges on `after` and keep `ready` sorted."
    ),
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(V58).as_posix()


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
        for sub in ("tasks", "holdout", "repos"):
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
    if task["mode"] == "simple":
        return {"type": "simple", "buggy_function": task["buggy_function"]}
    if task["mode"] == "call_graph":
        return {"type": "call_graph", "wrapper": task["wrapper"],
                "helper": task["helper"]}
    if task["mode"] == "method_helper":
        return {"type": "method_helper", "method": task["method"],
                "helper": task["helper"]}
    return {"type": "traceback", "buggy_function": task["buggy_function"]}


def main() -> int:
    clashes = sorted(set(TASKS) & prior_names())
    if clashes:
        raise SystemExit(f"repo names already used: {clashes}")

    V58.mkdir(parents=True, exist_ok=True)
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

        module_count = sum(1 for _ in (repo_dir / name).glob("*.py"))
        assert 4 <= module_count <= 6, (name, module_count)
        original = run_pytest(repo_dir)
        fixed_dir = FIXED / name
        for path, text in task["fixed"].items():
            write_text(fixed_dir / path, text)

        imports_ok = all(
            module_imports(repo_dir / path) == module_imports(fixed_dir / path)
            for path in task["fixed"])

        work = Path(tempfile.mkdtemp(prefix=f"v58_{name}_"))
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
        if loc["type"] == "simple":
            naming_ok = any(loc["buggy_function"] in node
                            for node in original["failed_tests"])
        elif loc["type"] in ("call_graph", "method_helper"):
            naming_ok = all(loc["helper"] not in node
                            for node in original["failed_tests"])
        else:
            naming_ok = all(loc["buggy_function"] not in node
                            for node in original["failed_tests"])
        ok = (original["exit_code"] == 1
              and 2 <= failures <= 4
              and 5 <= total_tests <= 8
              and fixed_run["exit_code"] == 0
              and not fixed_run["failed_tests"]
              and 4 <= module_count <= 6
              and naming_ok
              and imports_ok)
        verification["all_ok"] &= ok

        tree = sorted(task["files"])
        hashes = {path: sha256(repo_dir / path) for path in task["files"]}
        fixed_hashes = {path: sha256(fixed_dir / path)
                        for path in task["fixed"]}
        verification["repos"].append({
            "repo": name,
            "modules": module_count,
            "tests": total_tests,
            "failures": failures,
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
        print(f"{name}: modules={module_count} tests={total_tests} "
              f"failures={failures} mode={loc['type']} naming_ok={naming_ok} "
              f"imports_ok={imports_ok} orig={original['tail']!r} "
              f"fixed={fixed_run['tail']!r} ok={ok}", flush=True)

    repo_files = sorted(p for p in REPOS.rglob("*") if p.is_file())
    fixed_files = sorted(p for p in FIXED.rglob("*") if p.is_file())
    task_bundle = bundle_sha(repo_files)
    verification["task_bundle_sha256"] = task_bundle
    verification["repo_file_count"] = len(repo_files)
    verification["fixed_file_count"] = len(fixed_files)
    write_text(V58 / "verification.json",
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
        "# v58 six-repo multi-module holdout",
        "",
        "Status: tasks and local verification are frozen. No GPU, no model",
        "runs, no training, no commit, and no Terminal-Bench data read or",
        "used. These repos are evaluation inputs for the v57-style repo",
        "formatter, not training data.",
        "",
        "## Layout",
        "",
        "```",
        "data/terminal_tool_v58/",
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
        "cd data/terminal_tool_v58/repos/<repo>",
        "python -m pytest -q",
        "```",
        "",
        "## Localization modes",
        "",
        "| repo | mode | wrapper / method | buggy helper or function |",
        "|---|---|---|---|",
        "| `slotplan` | simple | - | `max_non_overlapping` |",
        "| `semvercmp` | simple | - | `compare_versions` |",
        "| `ringlog` | call graph | `RingBuffer.push` | `advance` |",
        "| `jsonptr` | call graph | `Document.resolve` | `parse_pointer` |",
        "| `ratelimit` | method helper | `TokenBucket.allow` | `refill_tokens` |",
        "| `depsolve` | traceback | - | `install_order` |",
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
        "| repo | modules | tests | failures | original | fixed |",
        "|---|---:|---:|---:|---|---|",
    ]
    for entry in verification["repos"]:
        plan.append(
            f"| `{entry['repo']}` | {entry['modules']} | {entry['tests']} | "
            f"{entry['failures']} | `{entry['original']['tail']}` (exit "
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
        "- original: `python -m pytest -q` -> exit 1, 2-4 failing tests",
        "- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0",
        "- each fix rewrites one function body and leaves module-level imports",
        "  unchanged",
        "- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in",
        "  `repos/`, sorted by path relative to `data/terminal_tool_v58`",
        f"- bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v58/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "",
    ]
    write_text(V58 / "PLAN.md", "\n".join(plan))

    print(json.dumps({
        "repos": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V58 / "verification.json"),
        "plan": rel(V58 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
