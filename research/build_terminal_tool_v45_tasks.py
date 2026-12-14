"""Build and verify the twelve v45 held-out code-repair tasks.

This bundle is a one-shot generalization holdout for the frozen v44 1.5B
terminal policy: it is never trained on. Each buggy body is a short wrong
algorithm, and every fixed body requires a loop/conditional/accumulator/index
rewrite (at least two added lines, never a single literal or operator swap).
The builder rejects names already used by v33-v44, runs local pytest checks for
both variants, records the exact output tails, and refuses any fix that adds
fewer than two lines.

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
V45 = ROOT / "data" / "terminal_tool_v45"
TASKS_ROOT = V45 / "tasks"
PRIOR_VERSIONS = tuple(f"v{number}" for number in range(33, 45))

TASKS = {
    "spiral_order": {
        "buggy": '''def spiral_order(grid):
    """Return grid values in clockwise spiral order from the top left."""
    return [value for row in grid for value in row]
''',
        "fixed": '''def spiral_order(grid):
    """Return grid values in clockwise spiral order from the top left."""
    if not grid:
        return []
    result = []
    rows, cols = len(grid), len(grid[0])
    top, bottom = 0, rows - 1
    left, right = 0, cols - 1
    while len(result) < rows * cols:
        for col in range(left, right + 1):
            result.append(grid[top][col])
        top += 1
        for row in range(top, bottom + 1):
            result.append(grid[row][right])
        right -= 1
        if top <= bottom:
            for col in range(right, left - 1, -1):
                result.append(grid[bottom][col])
            bottom -= 1
        if left <= right:
            for row in range(bottom, top - 1, -1):
                result.append(grid[row][left])
            left += 1
    return result
''',
        "tests": '''from buggy import spiral_order


def test_three_by_three():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert spiral_order(grid) == [1, 2, 3, 6, 9, 8, 7, 4, 5]


def test_two_by_two():
    assert spiral_order([[1, 2], [3, 4]]) == [1, 2, 4, 3]


def test_single_cell():
    assert spiral_order([[1]]) == [1]


def test_empty_grid():
    assert spiral_order([]) == []


def test_wide_grid():
    grid = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]
    assert spiral_order(grid) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]


def test_tall_grid():
    assert spiral_order([[1], [2], [3]]) == [1, 2, 3]
''',
    },
    "expand_run_length": {
        "buggy": '''def expand_run_length(text):
    """Expand a run-length encoded string such as "a3b2c" into "aaabbc"."""
    letters = []
    for index in range(0, len(text), 2):
        letters.append(text[index] * int(text[index + 1]))
    return "".join(letters)
''',
        "fixed": '''def expand_run_length(text):
    """Expand a run-length encoded string such as "a3b2c" into "aaabbc"."""
    letters = []
    index = 0
    while index < len(text):
        char = text[index]
        index += 1
        digits = ""
        while index < len(text) and text[index].isdigit():
            digits += text[index]
            index += 1
        if digits == "":
            letters.append(char)
        else:
            letters.append(char * int(digits))
    return "".join(letters)
''',
        "tests": '''from buggy import expand_run_length


def test_single_digit_runs():
    assert expand_run_length("a3b2c") == "aaabbc"


def test_multi_digit_run():
    assert expand_run_length("ab12") == "a" + "b" * 12


def test_missing_run_is_single_letter():
    assert expand_run_length("z") == "z"


def test_mixed_counts():
    assert expand_run_length("A2B10") == "AA" + "B" * 10
''',
    },
    "simplify_path": {
        "buggy": '''def simplify_path(path):
    """Collapse "." and ".." segments in an absolute Unix path."""
    segments = [segment for segment in path.split("/") if segment and segment != "."]
    cleaned = [segment for segment in segments if segment != ".."]
    return "/" + "/".join(cleaned)
''',
        "fixed": '''def simplify_path(path):
    """Collapse "." and ".." segments in an absolute Unix path."""
    parts = []
    for segment in path.split("/"):
        if segment == "" or segment == ".":
            continue
        if segment == "..":
            if parts:
                parts.pop()
        else:
            parts.append(segment)
    return "/" + "/".join(parts)
''',
        "tests": '''from buggy import simplify_path


def test_parent_climbs_out():
    assert simplify_path("/a/./b/../../c") == "/c"


def test_repeated_slashes():
    assert simplify_path("/a//b/") == "/a/b"


def test_root_parent_keeps_root():
    assert simplify_path("/../") == "/"


def test_partial_parent_move():
    assert simplify_path("/x/y/../z") == "/x/z"
''',
    },
    "next_greater": {
        "buggy": '''def next_greater(values):
    """Return the next greater value to the right, or -1 when none exists."""
    result = []
    for index, value in enumerate(values):
        if index + 1 < len(values):
            result.append(values[index + 1])
        else:
            result.append(-1)
    return result
''',
        "fixed": '''def next_greater(values):
    """Return the next greater value to the right, or -1 when none exists."""
    result = [-1] * len(values)
    pending = []
    for index, value in enumerate(values):
        while pending and values[pending[-1]] < value:
            result[pending.pop()] = value
        pending.append(index)
    return result
''',
        "tests": '''from buggy import next_greater


def test_valley():
    assert next_greater([2, 1, 3]) == [3, 3, -1]


def test_mixed_order():
    assert next_greater([1, 3, 2, 4]) == [3, 4, 4, -1]


def test_decreasing():
    assert next_greater([5, 4, 3]) == [-1, -1, -1]


def test_single_value():
    assert next_greater([7]) == [-1]


def test_increasing():
    assert next_greater([1, 2, 3, 4]) == [2, 3, 4, -1]
''',
    },
    "evaluate_rpn": {
        "buggy": '''def evaluate_rpn(tokens):
    """Evaluate a list of tokens in reverse Polish notation using ints."""
    numbers = [int(token) for token in tokens if token not in "+-*/"]
    return sum(numbers)
''',
        "fixed": '''def evaluate_rpn(tokens):
    """Evaluate a list of tokens in reverse Polish notation using ints."""
    stack = []
    for token in tokens:
        if token in {"+", "-", "*", "/"}:
            right = stack.pop()
            left = stack.pop()
            if token == "+":
                stack.append(left + right)
            elif token == "-":
                stack.append(left - right)
            elif token == "*":
                stack.append(left * right)
            else:
                stack.append(int(left / right))
        else:
            stack.append(int(token))
    return stack[0]
''',
        "tests": '''from buggy import evaluate_rpn


def test_add_then_multiply():
    assert evaluate_rpn(["2", "1", "+", "3", "*"]) == 9


def test_integer_division_then_add():
    assert evaluate_rpn(["4", "13", "5", "/", "+"]) == 6


def test_subtraction_order():
    assert evaluate_rpn(["10", "3", "-"]) == 7


def test_single_number():
    assert evaluate_rpn(["7"]) == 7


def test_long_expression():
    assert evaluate_rpn(["5", "1", "2", "+", "4", "*", "+", "3", "-"]) == 14
''',
    },
    "word_wrap": {
        "buggy": '''def word_wrap(text, width):
    """Wrap text into lines of at most width characters, splitting on spaces."""
    words = text.split()
    return [" ".join(words[index:index + width]) for index in range(0, len(words), width)]
''',
        "fixed": '''def word_wrap(text, width):
    """Wrap text into lines of at most width characters, splitting on spaces."""
    lines = []
    current = ""
    for word in text.split():
        if current == "":
            current = word
        elif len(current) + 1 + len(word) <= width:
            current = current + " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines
''',
        "tests": '''from buggy import word_wrap


def test_splits_on_width_not_word_count():
    assert word_wrap("the quick brown fox jumps", 10) == ["the quick", "brown fox", "jumps"]


def test_short_width():
    assert word_wrap("a b c d", 3) == ["a b", "c d"]


def test_everything_fits():
    assert word_wrap("hello world", 11) == ["hello world"]


def test_empty_text():
    assert word_wrap("", 5) == []


def test_even_split():
    assert word_wrap("one two three four", 7) == ["one two", "three", "four"]
''',
    },
    "anagram_groups": {
        "buggy": '''def anagram_groups(words):
    """Group words that are anagrams, keeping first appearance order."""
    return [[word for word in words if sorted(word) == sorted(words[0])]]
''',
        "fixed": '''def anagram_groups(words):
    """Group words that are anagrams, keeping first appearance order."""
    groups = {}
    order = []
    for word in words:
        key = "".join(sorted(word))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(word)
    return [groups[key] for key in order]
''',
        "tests": '''from buggy import anagram_groups


def test_three_groups():
    words = ["eat", "tea", "tan", "ate", "nat", "bat"]
    assert anagram_groups(words) == [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]


def test_single_word():
    assert anagram_groups(["abc"]) == [["abc"]]


def test_no_anagrams():
    assert anagram_groups(["a", "b"]) == [["a"], ["b"]]


def test_empty_input():
    assert anagram_groups([]) == []


def test_group_order_follows_first_seen():
    words = ["listen", "silent", "google", "enlist", "gooegl"]
    assert anagram_groups(words) == [["listen", "silent", "enlist"], ["google", "gooegl"]]
''',
    },
    "count_paths": {
        "buggy": '''def count_paths(grid):
    """Count right/down paths from the top left to the bottom right.

    Cells holding 1 are blocked; 0 cells are free.
    """
    if any(1 in row for row in grid):
        return 0
    return 1
''',
        "fixed": '''def count_paths(grid):
    """Count right/down paths from the top left to the bottom right.

    Cells holding 1 are blocked; 0 cells are free.
    """
    if not grid or not grid[0]:
        return 0
    rows = len(grid)
    cols = len(grid[0])
    ways = [[0] * cols for _ in range(rows)]
    for row in range(rows):
        for col in range(cols):
            if grid[row][col] == 1:
                continue
            if row == 0 and col == 0:
                ways[row][col] = 1
                continue
            above = ways[row - 1][col] if row > 0 else 0
            left = ways[row][col - 1] if col > 0 else 0
            ways[row][col] = above + left
    return ways[rows - 1][cols - 1]
''',
        "tests": '''from buggy import count_paths


def test_two_by_two_open():
    assert count_paths([[0, 0], [0, 0]]) == 2


def test_two_by_three_open():
    assert count_paths([[0, 0, 0], [0, 0, 0]]) == 3


def test_end_blocked():
    assert count_paths([[0, 0], [0, 1]]) == 0


def test_block_in_first_row_forces_turn():
    assert count_paths([[0, 1], [0, 0]]) == 1


def test_center_blocked():
    grid = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
    assert count_paths(grid) == 2


def test_single_cell():
    assert count_paths([[0]]) == 1
''',
    },
    "column_sums": {
        "buggy": '''def column_sums(rows):
    """Sum a ragged grid column by column, padding missing cells with zero."""
    return [sum(row) for row in rows]
''',
        "fixed": '''def column_sums(rows):
    """Sum a ragged grid column by column, padding missing cells with zero."""
    width = max((len(row) for row in rows), default=0)
    totals = [0] * width
    for row in rows:
        for index, value in enumerate(row):
            totals[index] += value
    return totals
''',
        "tests": '''from buggy import column_sums


def test_square_grid():
    assert column_sums([[1, 2, 3], [4, 5, 6]]) == [5, 7, 9]


def test_ragged_grid():
    assert column_sums([[1], [2, 3], [4, 5, 6]]) == [7, 8, 6]


def test_empty_grid():
    assert column_sums([]) == []


def test_zero_grid():
    assert column_sums([[0, 0], [0, 0]]) == [0, 0]


def test_mixed_widths():
    assert column_sums([[5, 5], [1], [9, 1, 1]]) == [15, 6, 1]
''',
    },
    "split_csv": {
        "buggy": '''def split_csv(line):
    """Split one CSV line into fields, honouring double-quoted fields."""
    return [field.strip('"') for field in line.split(",")]
''',
        "fixed": '''def split_csv(line):
    """Split one CSV line into fields, honouring double-quoted fields."""
    fields = []
    current = []
    quoted = False
    index = 0
    while index < len(line):
        char = line[index]
        if quoted:
            if char == '"':
                if index + 1 < len(line) and line[index + 1] == '"':
                    current.append('"')
                    index += 1
                else:
                    quoted = False
            else:
                current.append(char)
        elif char == '"':
            quoted = True
        elif char == ",":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    fields.append("".join(current))
    return fields
''',
        "tests": '''from buggy import split_csv


def test_plain_fields():
    assert split_csv("a,b,c") == ["a", "b", "c"]


def test_comma_inside_quotes():
    assert split_csv('"a,b",c') == ["a,b", "c"]


def test_escaped_quotes():
    assert split_csv('"he said ""hi""",ok') == ['he said "hi"', "ok"]


def test_empty_line():
    assert split_csv("") == [""]


def test_quoted_field_in_middle():
    assert split_csv('a,"b,c",d') == ["a", "b,c", "d"]
''',
    },
    "index_words": {
        "buggy": '''def index_words(text):
    """Map each word to the list of its zero-based positions in text."""
    words = text.split()
    return {word: words.index(word) for word in words}
''',
        "fixed": '''def index_words(text):
    """Map each word to the list of its zero-based positions in text."""
    positions = {}
    for index, word in enumerate(text.split()):
        if word not in positions:
            positions[word] = []
        positions[word].append(index)
    return positions
''',
        "tests": '''from buggy import index_words


def test_repeated_words():
    assert index_words("a b a c b") == {"a": [0, 2], "b": [1, 4], "c": [3]}


def test_all_unique():
    assert index_words("x y z") == {"x": [0], "y": [1], "z": [2]}


def test_empty_text():
    assert index_words("") == {}


def test_single_repeated_word():
    assert index_words("go go go") == {"go": [0, 1, 2]}
''',
    },
    "run_ledger": {
        "buggy": '''def run_ledger(start, transactions):
    """Apply transactions in order and return the balance after each one."""
    balance = start
    for kind, amount in transactions:
        balance += amount if kind == "deposit" else -amount
    return [balance]
''',
        "fixed": '''def run_ledger(start, transactions):
    """Apply transactions in order and return the balance after each one.

    Withdrawals larger than the current balance are skipped but still leave a
    balance entry. Any kind other than "deposit" or "withdraw" raises
    ValueError.
    """
    balance = start
    history = []
    for kind, amount in transactions:
        if kind == "deposit":
            balance += amount
        elif kind == "withdraw":
            if amount <= balance:
                balance -= amount
        else:
            raise ValueError("unknown kind: " + str(kind))
        history.append(balance)
    return history
''',
        "tests": '''import pytest

from buggy import run_ledger


def test_deposit_and_withdraw_history():
    assert run_ledger(100, [("withdraw", 30), ("deposit", 5)]) == [70, 75]


def test_overdraft_is_skipped():
    assert run_ledger(50, [("withdraw", 80), ("deposit", 10)]) == [50, 60]


def test_empty_history():
    assert run_ledger(0, []) == []


def test_single_deposit():
    assert run_ledger(20, [("deposit", 5)]) == [25]


def test_repeated_overdraft_attempts():
    assert run_ledger(10, [("withdraw", 10), ("withdraw", 1), ("withdraw", 5)]) == [0, 0, 0]


def test_unknown_kind_rejected():
    with pytest.raises(ValueError):
        run_ledger(10, [("transfer", 5)])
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
    work = Path(tempfile.mkdtemp(prefix="v45_task_"))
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
              and added >= 2)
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
    write_text(V45 / "verification.json",
               json.dumps(verification, indent=2) + "\n")

    lines = [
        "# v45 held-out code-repair bundle",
        "",
        "Status: tasks and local verification are frozen. No GPU, no",
        "Colab/Kaggle job, no training, no commit, and no Terminal-Bench data",
        "read or used. This bundle exists once for a single generalization",
        "measurement of the frozen v44 1.5B terminal adapter, without any",
        "training on these tasks.",
        "",
        "## Held-out tasks",
        "",
        f"- tasks: {len(TASKS)}",
        f"- task bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v45/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "- bundle hash rule: sha256 over `relpath + NUL + bytes + NUL` for",
        "  every task file, sorted by repo-relative path",
        "- each fix is a loop/conditional/accumulator/index rewrite adding at",
        "  least two lines; no single literal or operator swaps",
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
        "- run once against the frozen v44 adapter; do not train on it",
        "- record pass/fail per task before and after the repair attempt",
        "- keep the failed runs and exact tails",
        "",
    ]
    write_text(V45 / "PLAN.md", "\n".join(lines))

    print(json.dumps({
        "tasks": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V45 / "verification.json"),
        "plan": rel(V45 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
