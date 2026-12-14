"""Build and verify the twelve final v46 held-out code-repair tasks.

This is the last one-shot generalization holdout for the frozen terminal
policy after the v45 diagnostic: it is never trained on. Each buggy body is a
short wrong algorithm, and every fixed body needs a real control-flow change
(loop, conditional, recursion, accumulator or index rewrite) adding 5-25
lines -- never a single literal or operator swap. Concepts are kept disjoint
from the v45 bundle (spiral, RPN, run-length, word wrap, anagrams, CSV, paths,
ledger, next-greater, column sums, simplify path, index words).

The builder rejects names already used by v33-v45, runs local pytest checks for
both variants, records the exact output tails, and refuses any fix outside the
5-25 added-line window.

Local only: no GPU, no Colab/Kaggle job, no training, no commit, and no
Terminal-Bench data is read.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V46 = ROOT / "data" / "terminal_tool_v46"
TASKS_ROOT = V46 / "tasks"
PRIOR_VERSIONS = tuple(f"v{number}" for number in range(33, 46))

TASKS = {
    "deep_merge": {
        "buggy": '''def deep_merge(base, override):
    """Recursively merge override into base without mutating either input."""
    merged = dict(base)
    merged.update(override)
    return merged
''',
        "fixed": '''def deep_merge(base, override):
    """Recursively merge override into base without mutating either input."""
    merged = {}
    for key, value in base.items():
        if isinstance(value, dict):
            merged[key] = deep_merge(value, {})
        else:
            merged[key] = value
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        elif isinstance(value, dict):
            merged[key] = deep_merge({}, value)
        else:
            merged[key] = value
    return merged
''',
        "tests": '''from buggy import deep_merge


def test_flat_override():
    assert deep_merge({"a": 1}, {"b": 2}) == {"a": 1, "b": 2}


def test_nested_merge():
    base = {"a": {"x": 1, "y": 2}}
    override = {"a": {"y": 3, "z": 4}}
    assert deep_merge(base, override) == {"a": {"x": 1, "y": 3, "z": 4}}


def test_deep_nesting():
    base = {"a": {"b": {"c": 1}}}
    override = {"a": {"b": {"d": 2}}}
    assert deep_merge(base, override) == {"a": {"b": {"c": 1, "d": 2}}}


def test_inputs_are_not_mutated():
    base = {"a": {"x": 1}}
    override = {"a": {"y": 2}}
    deep_merge(base, override)
    assert base == {"a": {"x": 1}}
    assert override == {"a": {"y": 2}}


def test_type_replacement():
    assert deep_merge({"a": {"x": 1}}, {"a": 5}) == {"a": 5}


def test_override_only_nested():
    assert deep_merge({}, {"a": {"x": 1}}) == {"a": {"x": 1}}
''',
    },
    "pack_bins": {
        "buggy": '''def pack_bins(items, capacity):
    """Pack items into bins of the given capacity, keeping input order."""
    return [items[index:index + capacity]
            for index in range(0, len(items), capacity)]
''',
        "fixed": '''def pack_bins(items, capacity):
    """Pack items into the first bin that still has room, keeping order."""
    bins = []
    remaining = []
    for item in items:
        if item > capacity:
            raise ValueError("item larger than capacity")
        placed = False
        for index in range(len(bins)):
            if remaining[index] >= item:
                bins[index].append(item)
                remaining[index] -= item
                placed = True
                break
        if not placed:
            bins.append([item])
            remaining.append(capacity - item)
    return bins
''',
        "tests": '''import pytest

from buggy import pack_bins


def test_exact_fit():
    assert pack_bins([4, 4, 4], 8) == [[4, 4], [4]]


def test_first_fit_reuse():
    assert pack_bins([3, 5, 2, 6], 8) == [[3, 5], [2, 6]]


def test_multiple_bins():
    assert pack_bins([1, 2, 3, 4], 5) == [[1, 2], [3], [4]]


def test_empty_items():
    assert pack_bins([], 5) == []


def test_item_too_large():
    with pytest.raises(ValueError):
        pack_bins([9], 5)


def test_two_full_bins():
    assert pack_bins([5, 5], 5) == [[5], [5]]
''',
    },
    "base_convert": {
        "buggy": '''def base_convert(number, base):
    """Render number in the given base (2-16), using uppercase digits."""
    return str(number)
''',
        "fixed": '''def base_convert(number, base):
    """Render number in the given base (2-16), using uppercase digits."""
    if base < 2 or base > 16:
        raise ValueError("base out of range")
    digits = "0123456789ABCDEF"
    if number == 0:
        return "0"
    sign = "-" if number < 0 else ""
    value = abs(number)
    out = []
    while value:
        out.append(digits[value % base])
        value //= base
    return sign + "".join(reversed(out))
''',
        "tests": '''import pytest

from buggy import base_convert


def test_hex():
    assert base_convert(255, 16) == "FF"


def test_negative_binary():
    assert base_convert(-10, 2) == "-1010"


def test_zero():
    assert base_convert(0, 8) == "0"


def test_small_binary():
    assert base_convert(5, 2) == "101"


def test_hex_large():
    assert base_convert(1000, 16) == "3E8"


def test_bad_base():
    with pytest.raises(ValueError):
        base_convert(7, 1)
''',
    },
    "rain_water": {
        "buggy": '''def rain_water(heights):
    """Return how much water is trapped between the bars."""
    return max(heights, default=0) - min(heights, default=0)
''',
        "fixed": '''def rain_water(heights):
    """Return how much water is trapped between the bars."""
    if not heights:
        return 0
    left, right = 0, len(heights) - 1
    left_max, right_max = heights[left], heights[right]
    total = 0
    while left < right:
        if left_max <= right_max:
            left += 1
            left_max = max(left_max, heights[left])
            total += left_max - heights[left]
        else:
            right -= 1
            right_max = max(right_max, heights[right])
            total += right_max - heights[right]
    return total
''',
        "tests": '''from buggy import rain_water


def test_classic_profile():
    heights = [0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]
    assert rain_water(heights) == 6


def test_two_pools():
    assert rain_water([4, 2, 0, 3, 2, 5]) == 9


def test_empty_profile():
    assert rain_water([]) == 0


def test_strictly_rising():
    assert rain_water([1, 2, 3]) == 0


def test_single_pool():
    assert rain_water([3, 0, 3]) == 3
''',
    },
    "lis_length": {
        "buggy": '''def lis_length(values):
    """Return the length of the longest strictly increasing subsequence."""
    return len(set(values))
''',
        "fixed": '''def lis_length(values):
    """Return the length of the longest strictly increasing subsequence."""
    if not values:
        return 0
    best = [1] * len(values)
    for index in range(1, len(values)):
        for earlier in range(index):
            if values[earlier] < values[index]:
                best[index] = max(best[index], best[earlier] + 1)
    return max(best)
''',
        "tests": '''from buggy import lis_length


def test_classic():
    assert lis_length([10, 9, 2, 5, 3, 7, 101, 18]) == 4


def test_strictly_rising():
    assert lis_length([1, 2, 3, 4]) == 4


def test_all_equal():
    assert lis_length([5, 5, 5]) == 1


def test_empty():
    assert lis_length([]) == 0


def test_short_mix():
    assert lis_length([3, 1, 2]) == 2


def test_alternating():
    assert lis_length([1, 3, 2, 4, 3, 5]) == 4
''',
    },
    "min_coins": {
        "buggy": '''def min_coins(coins, amount):
    """Return the fewest coins needed to make amount, or -1 if impossible."""
    return amount // max(coins) if coins else -1
''',
        "fixed": '''def min_coins(coins, amount):
    """Return the fewest coins needed to make amount, or -1 if impossible."""
    if amount < 0:
        raise ValueError("negative amount")
    unreachable = amount + 1
    best = [0] + [unreachable] * amount
    for value in range(1, amount + 1):
        for coin in coins:
            if coin <= value:
                best[value] = min(best[value], best[value - coin] + 1)
    return -1 if best[amount] == unreachable else best[amount]
''',
        "tests": '''import pytest

from buggy import min_coins


def test_standard_change():
    assert min_coins([1, 2, 5], 11) == 3


def test_impossible_amount():
    assert min_coins([2], 3) == -1


def test_zero_amount():
    assert min_coins([1], 0) == 0


def test_no_combination():
    assert min_coins([5, 7], 11) == -1


def test_three_coins():
    assert min_coins([2, 3, 7], 12) == 3


def test_no_coin_types():
    assert min_coins([], 5) == -1


def test_negative_amount():
    with pytest.raises(ValueError):
        min_coins([1], -1)
''',
    },
    "count_inversions": {
        "buggy": '''def count_inversions(values):
    """Count pairs where an earlier value is greater than a later value."""
    return sum(1 for left, right in zip(values, values[1:]) if left > right)
''',
        "fixed": '''def count_inversions(values):
    """Count pairs where an earlier value is greater than a later value."""
    def merge_sort(items):
        if len(items) < 2:
            return items, 0
        middle = len(items) // 2
        left, left_count = merge_sort(items[:middle])
        right, right_count = merge_sort(items[middle:])
        merged = []
        total = left_count + right_count
        i = 0
        j = 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                total += len(left) - i
                j += 1
        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged, total

    return merge_sort(list(values))[1]
''',
        "tests": '''from buggy import count_inversions


def test_mixed():
    assert count_inversions([2, 4, 1, 3, 5]) == 3


def test_reversed():
    assert count_inversions([5, 4, 3, 2, 1]) == 10


def test_sorted():
    assert count_inversions([1, 2, 3]) == 0


def test_empty():
    assert count_inversions([]) == 0


def test_duplicates():
    assert count_inversions([2, 1, 2, 1]) == 3


def test_one_swap():
    assert count_inversions([1, 3, 2]) == 1
''',
    },
    "topo_order": {
        "buggy": '''def topo_order(nodes, edges):
    """Return a topological order, or raise ValueError when a cycle exists."""
    return list(range(nodes))
''',
        "fixed": '''import heapq


def topo_order(nodes, edges):
    """Return a topological order, or raise ValueError when a cycle exists."""
    graph = {node: [] for node in range(nodes)}
    indegree = [0] * nodes
    for before, after in edges:
        graph[before].append(after)
        indegree[after] += 1
    ready = [node for node in range(nodes) if indegree[node] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for after in graph[node]:
            indegree[after] -= 1
            if indegree[after] == 0:
                heapq.heappush(ready, after)
    if len(order) != nodes:
        raise ValueError("cycle detected")
    return order
''',
        "tests": '''import pytest

from buggy import topo_order


def test_reverse_chain():
    assert topo_order(3, [(1, 0), (2, 1)]) == [2, 1, 0]


def test_diamond():
    assert topo_order(4, [(0, 2), (1, 2), (2, 3)]) == [0, 1, 2, 3]


def test_no_edges():
    assert topo_order(3, []) == [0, 1, 2]


def test_cycle_rejected():
    with pytest.raises(ValueError):
        topo_order(2, [(0, 1), (1, 0)])


def test_heap_order():
    edges = [(3, 0), (1, 0), (2, 1), (2, 3), (4, 2)]
    assert topo_order(5, edges) == [4, 2, 1, 3, 0]
''',
    },
    "hanoi_moves": {
        "buggy": '''def hanoi_moves(disks):
    """Return the moves that solve the Towers of Hanoi with the given disks."""
    return [(disk, "A", "C") for disk in range(1, disks + 1)]
''',
        "fixed": '''def hanoi_moves(disks):
    """Return the moves that solve the Towers of Hanoi with the given disks."""
    moves = []

    def solve(count, source, target, spare):
        if count == 0:
            return
        solve(count - 1, source, spare, target)
        moves.append((count, source, target))
        solve(count - 1, spare, target, source)

    solve(disks, "A", "C", "B")
    return moves
''',
        "tests": '''from buggy import hanoi_moves


def test_one_disk():
    assert hanoi_moves(1) == [(1, "A", "C")]


def test_two_disks():
    moves = [(1, "A", "B"), (2, "A", "C"), (1, "B", "C")]
    assert hanoi_moves(2) == moves


def test_three_disks():
    moves = [
        (1, "A", "C"),
        (2, "A", "B"),
        (1, "C", "B"),
        (3, "A", "C"),
        (1, "B", "A"),
        (2, "B", "C"),
        (1, "A", "C"),
    ]
    assert hanoi_moves(3) == moves


def test_zero_disks():
    assert hanoi_moves(0) == []


def test_move_count():
    assert len(hanoi_moves(5)) == 31
''',
    },
    "majority_element": {
        "buggy": '''def majority_element(values):
    """Return the value that appears more than half the time, else None."""
    return max(values, key=values.count) if values else None
''',
        "fixed": '''def majority_element(values):
    """Return the value that appears more than half the time, else None."""
    candidate = None
    balance = 0
    for value in values:
        if balance == 0:
            candidate = value
            balance = 1
        elif value == candidate:
            balance += 1
        else:
            balance -= 1
    if candidate is None:
        return None
    if values.count(candidate) * 2 > len(values):
        return candidate
    return None
''',
        "tests": '''from buggy import majority_element


def test_clear_majority():
    assert majority_element([2, 2, 1, 1, 1, 2, 2]) == 2


def test_no_majority_three_way():
    assert majority_element([1, 2, 3]) is None


def test_near_majority():
    assert majority_element([1, 1, 2, 3]) is None


def test_majority_at_end():
    assert majority_element([3, 3, 4, 4, 4]) == 4


def test_empty():
    assert majority_element([]) is None


def test_single():
    assert majority_element([5]) == 5
''',
    },
    "pair_sums": {
        "buggy": '''def pair_sums(values, target):
    """Count index pairs whose values add up to target."""
    return len([value for value in values if target - value in values]) // 2
''',
        "fixed": '''def pair_sums(values, target):
    """Count index pairs whose values add up to target."""
    seen = {}
    total = 0
    for value in values:
        total += seen.get(target - value, 0)
        seen[value] = seen.get(value, 0) + 1
    return total
''',
        "tests": '''from buggy import pair_sums


def test_three_equal_ones():
    assert pair_sums([1, 1, 1], 2) == 3


def test_four_zeros():
    assert pair_sums([0, 0, 0, 0], 0) == 6


def test_distinct_pairs():
    assert pair_sums([1, 2, 3, 4], 5) == 2


def test_single_pair():
    assert pair_sums([1, 2], 3) == 1


def test_empty():
    assert pair_sums([], 5) == 0


def test_three_twos():
    assert pair_sums([2, 2, 2], 4) == 3
''',
    },
    "nth_prime": {
        "buggy": '''def nth_prime(count):
    """Return the count-th prime, counting from 1."""
    return count * 2 - 1
''',
        "fixed": '''import math


def nth_prime(count):
    """Return the count-th prime, counting from 1."""
    if count < 1:
        raise ValueError("count must be positive")
    if count < 6:
        limit = 15
    else:
        limit = int(count * (math.log(count) + math.log(math.log(count)))) + 10
    while True:
        sieve = [True] * (limit + 1)
        sieve[0] = sieve[1] = False
        for number in range(2, int(limit ** 0.5) + 1):
            if sieve[number]:
                for multiple in range(number * number, limit + 1, number):
                    sieve[multiple] = False
        primes = [index for index, flag in enumerate(sieve) if flag]
        if len(primes) >= count:
            return primes[count - 1]
        limit *= 2
''',
        "tests": '''import pytest

from buggy import nth_prime


def test_first_prime():
    assert nth_prime(1) == 2


def test_fifth_prime():
    assert nth_prime(5) == 11


def test_tenth_prime():
    assert nth_prime(10) == 29


def test_hundredth_prime():
    assert nth_prime(100) == 541


def test_zero_rejected():
    with pytest.raises(ValueError):
        nth_prime(0)


def test_second_prime():
    assert nth_prime(2) == 3
''',
    },
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def bundle_sha(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=rel):
        digest.update(rel(path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def added_lines(buggy: str, fixed: str) -> int:
    diff = difflib.unified_diff(buggy.splitlines(), fixed.splitlines(),
                                lineterm="")
    return sum(1 for line in diff
               if line.startswith("+") and not line.startswith("+++"))


def run_pytest(code: str, tests: str) -> dict:
    work = Path(tempfile.mkdtemp(prefix="v46_task_"))
    try:
        write_text(work / "buggy.py", code)
        write_text(work / "test_buggy.py", tests)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "test_buggy.py", "-q",
             "-p", "no:cacheprovider"],
            cwd=work, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=90)
        tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
        return {"exit_code": proc.returncode,
                "tail": tail[-1] if tail else ""}
    finally:
        shutil.rmtree(work, ignore_errors=True)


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
        tasks_root = root / "tasks"
        if tasks_root.is_dir():
            names.update(path.name for path in tasks_root.iterdir()
                         if path.is_dir())
        validation = root / "validation_tasks" / "validation.jsonl"
        if validation.is_file():
            names.update(row["task"] for row in
                         (json.loads(line) for line in
                          validation.read_text(encoding="utf-8").splitlines()
                          if line.strip()))
        holdout = root / "holdout"
        if holdout.is_dir():
            names.update(path.name for path in holdout.iterdir()
                         if path.is_dir())
    return names


def main() -> int:
    names = set(TASKS)
    if len(names) != len(TASKS):
        raise SystemExit("duplicate task name")
    clashes = sorted(names & prior_names())
    if clashes:
        raise SystemExit(f"task names already used: {clashes}")

    verification = {"all_ok": True, "split": "holdout", "code": []}
    per_task_hashes = {}
    for name, task in TASKS.items():
        task_dir = TASKS_ROOT / name
        for filename, key in (("buggy.py", "buggy"),
                              ("test_buggy.py", "tests"),
                              ("fixed.py", "fixed")):
            write_text(task_dir / filename, task[key])
        buggy = run_pytest(task["buggy"], task["tests"])
        fixed = run_pytest(task["fixed"], task["tests"])
        added = added_lines(task["buggy"], task["fixed"])
        ok = (buggy["exit_code"] != 0 and fixed["exit_code"] == 0
              and 5 <= added <= 25)
        verification["all_ok"] &= ok
        verification["code"].append({
            "task": name, "split": "holdout",
            "buggy": buggy, "fixed": fixed,
            "added_lines": added, "ok": ok,
        })
        per_task_hashes[name] = {
            "buggy.py": sha256(task_dir / "buggy.py"),
            "test_buggy.py": sha256(task_dir / "test_buggy.py"),
            "fixed.py": sha256(task_dir / "fixed.py"),
        }
        print(f"{name}: buggy={buggy['exit_code']} fixed={fixed['exit_code']} "
              f"added_lines={added} ok={ok}", flush=True)

    task_files = [path for path in TASKS_ROOT.rglob("*")
                  if path.is_file()
                  and "__pycache__" not in path.parts
                  and ".pytest_cache" not in path.parts
                  and path.suffix != ".pyc"]
    task_bundle = bundle_sha(task_files)
    verification["task_bundle_sha256"] = task_bundle
    write_text(V46 / "verification.json",
               json.dumps(verification, indent=2) + "\n")

    lines = [
        "# v46 final held-out code-repair bundle",
        "",
        "Status: tasks and local verification are frozen. No GPU, no",
        "Colab/Kaggle job, no training, no commit, and no Terminal-Bench data",
        "read or used. This is the final one-shot generalization holdout for",
        "terminal policies after the v45 diagnostic; it must never be trained",
        "on.",
        "",
        "## Held-out tasks",
        "",
        f"- tasks: {len(TASKS)}",
        f"- task bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v46/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "- bundle hash rule: sha256 over `relpath + NUL + bytes + NUL` for",
        "  every task file, sorted by repo-relative path",
        "- each fix is a loop/conditional/recursion/accumulator rewrite in",
        "  the 5-25 added-line window; no literal or operator swaps",
        "- concept set kept disjoint from v45 (spiral, RPN, run-length, word",
        "  wrap, anagrams, CSV, grid paths, ledger, next greater, column sums,",
        "  simplify path, index words)",
        "",
        "| task | added lines | buggy pytest | fixed pytest |",
        "|---|---:|---|---|",
    ]
    for row in verification["code"]:
        lines.append(
            f"| `{row['task']}` | {row['added_lines']} | "
            f"`{row['buggy']['tail']}` (exit {row['buggy']['exit_code']}) | "
            f"`{row['fixed']['tail']}` (exit {row['fixed']['exit_code']}) |")
    lines += [
        "",
        "Every task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Each",
        "buggy body is a short wrong algorithm; the fixed body needs real",
        "control flow, not a repaired constant.",
        "",
        "## File hashes (SHA-256)",
        "",
        "| task | buggy.py | test_buggy.py | fixed.py |",
        "|---|---|---|---|",
    ]
    for name, hashes in per_task_hashes.items():
        lines.append(f"| `{name}` | `{hashes['buggy.py']}` | "
                     f"`{hashes['test_buggy.py']}` | `{hashes['fixed.py']}` |")
    lines += [
        "",
        "## Use",
        "",
        "- run once against the frozen policy; do not train on it",
        "- record pass/fail per task before and after the repair attempt",
        "- keep the failed runs and exact tails",
        "",
    ]
    write_text(V46 / "PLAN.md", "\n".join(lines))

    print(json.dumps({
        "tasks": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V46 / "verification.json"),
        "plan": rel(V46 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
