"""Build and verify the three v55 repo-level formatter tasks.

Each repo is standard-library only, importable from its own root, and has one
real multi-line logic bug in a single module. The builder runs pytest on the
original repo (expects 2-3 failures), overlays the fixed module(s) on a temp
copy (expects a clean pass), enforces the failing-test naming rule, and records
exact tails, node ids and SHA-256 hashes.

Naming rule: bankkit and textpipe failing test names include the buggy
function name; mazelib failing names deliberately do not (traceback needed).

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
V55 = ROOT / "data" / "terminal_tool_v55"
REPOS = V55 / "repos"
FIXED = V55 / "fixed"

README = """# {name}

{summary}

## Run the tests

From this directory:

    python -m pytest -q

No installation is needed. The code uses only the Python standard library;
pytest is the only external test runner.
"""

TASKS = {
    "bankkit": {
        "summary": "A tiny accounts, transfer-fee and ledger example.",
        "buggy_function": "transfer_fee",
        "files": {
            "README.md": README.format(
                name="bankkit",
                summary="A tiny accounts, transfer-fee and ledger example.",
            ),
            "bankkit/__init__.py": '''"""Small accounts, transfers and ledger example."""
''',
            "bankkit/accounts.py": '''"""Bank accounts with guarded deposits and withdrawals."""


class Account:
    """A named balance in cents."""

    def __init__(self, owner, balance=0):
        if balance < 0:
            raise ValueError("balance must be non-negative")
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        """Add a positive amount to the balance."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.balance += amount

    def withdraw(self, amount):
        """Remove a positive amount, rejecting overdrafts."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise ValueError("insufficient funds")
        self.balance -= amount
''',
            "bankkit/ledger.py": '''"""Append-only ledger with per-kind totals."""


class Ledger:
    """Records (kind, amount) entries and totals them by kind."""

    def __init__(self):
        self.entries = []

    def record(self, kind, amount):
        """Store a positive entry under the given kind."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.entries.append((kind, amount))

    def total(self, kind):
        """Return the sum of all entries recorded under kind."""
        return sum(amount for entry_kind, amount in self.entries
                   if entry_kind == kind)
''',
            "bankkit/transfers.py": '''"""Transfer fees and account-to-account transfers."""

FEE_TIERS = ((10000, 0), (5000, 1), (0, 2))


def transfer_fee(amount):
    """Return the fee in cents: 0% at 100+, 1% at 50+, 2% below 50."""
    fee = 0
    for minimum, percent in FEE_TIERS:
        if amount >= minimum:
            fee += amount * percent // 100
    return fee


def transfer(source, target, amount):
    """Move amount from source to target, charging the fee to source."""
    fee = transfer_fee(amount)
    source.withdraw(amount + fee)
    target.deposit(amount)
    return fee
''',
            "tests/test_accounts.py": '''import pytest

from bankkit.accounts import Account


def test_deposit_and_withdraw_update_balance():
    account = Account("ada", 500)
    account.deposit(250)
    account.withdraw(100)
    assert account.balance == 650


def test_withdraw_rejects_insufficient_funds():
    account = Account("ada", 100)
    with pytest.raises(ValueError):
        account.withdraw(101)
    assert account.balance == 100
''',
            "tests/test_ledger.py": '''from bankkit.ledger import Ledger


def test_ledger_totals_entries_by_kind():
    ledger = Ledger()
    ledger.record("fee", 25)
    ledger.record("deposit", 500)
    ledger.record("fee", 75)
    assert ledger.total("fee") == 100
    assert ledger.total("deposit") == 500
    assert ledger.total("withdrawal") == 0
''',
            "tests/test_transfers.py": '''from bankkit.accounts import Account
from bankkit.transfers import transfer, transfer_fee


def test_transfer_fee_uses_the_matching_tier():
    assert transfer_fee(7500) == 75


def test_transfer_fee_is_free_above_threshold():
    assert transfer_fee(12000) == 0


def test_transfer_moves_money_and_charges_fee():
    source = Account("source", 1000)
    target = Account("target", 0)
    fee = transfer(source, target, 500)
    assert fee == 10
    assert source.balance == 490
    assert target.balance == 500
''',
        },
        "fixed": {
            "bankkit/transfers.py": '''"""Transfer fees and account-to-account transfers."""

FEE_TIERS = ((10000, 0), (5000, 1), (0, 2))


def transfer_fee(amount):
    """Return the fee in cents: 0% at 100+, 1% at 50+, 2% below 50."""
    for minimum, percent in FEE_TIERS:
        if amount >= minimum:
            return amount * percent // 100
    return 0


def transfer(source, target, amount):
    """Move amount from source to target, charging the fee to source."""
    fee = transfer_fee(amount)
    source.withdraw(amount + fee)
    target.deposit(amount)
    return fee
''',
        },
    },
    "textpipe": {
        "summary": "A tiny text normalization and tokenization pipeline.",
        "buggy_function": "normalize",
        "files": {
            "README.md": README.format(
                name="textpipe",
                summary="A tiny text normalization and tokenization pipeline.",
            ),
            "textpipe/__init__.py": '''"""Small normalization and tokenization helpers."""
''',
            "textpipe/normalize.py": '''"""Whitespace, punctuation and case normalization."""

import re

WHITESPACE_RE = re.compile(r"\\s+")


def collapse_spaces(text):
    """Collapse whitespace runs to one space and strip the ends."""
    return WHITESPACE_RE.sub(" ", text).strip()


def strip_punctuation(text):
    """Remove punctuation, keeping letters, digits and whitespace."""
    return "".join(char for char in text
                   if char.isalnum() or char.isspace())


def normalize(text):
    """Lowercase every word, strip punctuation and collapse whitespace."""
    cleaned = strip_punctuation(text)
    words = cleaned.split()
    normalized = []
    for index, word in enumerate(words):
        if index == 0:
            normalized.append(word.lower())
        else:
            normalized.append(word)
    return " ".join(normalized)
''',
            "textpipe/tokens.py": '''"""Word tokenization on top of normalization."""

from textpipe.normalize import normalize


def tokenize(text):
    """Split normalized text into word tokens."""
    return normalize(text).split()


def unique_tokens(text):
    """Return tokens in first-seen order without duplicates."""
    seen = set()
    ordered = []
    for token in tokenize(text):
        if token not in seen:
            seen.add(token)
            ordered.append(token)
    return ordered
''',
            "tests/test_normalize.py": '''from textpipe.normalize import collapse_spaces, normalize


def test_collapse_spaces_trims_repeated_whitespace():
    assert collapse_spaces("  a \\n b\\t ") == "a b"


def test_normalize_lowercases_every_word():
    assert normalize("Hello,   WORLD!") == "hello world"
''',
            "tests/test_tokens.py": '''from textpipe.tokens import tokenize, unique_tokens


def test_tokenize_handles_mixed_case():
    assert tokenize("One TWO") == ["one", "two"]


def test_unique_tokens_preserves_first_seen_order():
    assert unique_tokens("b a b c a") == ["b", "a", "c"]
''',
        },
        "fixed": {
            "textpipe/normalize.py": '''"""Whitespace, punctuation and case normalization."""

import re

WHITESPACE_RE = re.compile(r"\\s+")


def collapse_spaces(text):
    """Collapse whitespace runs to one space and strip the ends."""
    return WHITESPACE_RE.sub(" ", text).strip()


def strip_punctuation(text):
    """Remove punctuation, keeping letters, digits and whitespace."""
    return "".join(char for char in text
                   if char.isalnum() or char.isspace())


def normalize(text):
    """Lowercase every word, strip punctuation and collapse whitespace."""
    cleaned = strip_punctuation(text)
    words = cleaned.split()
    normalized = []
    for word in words:
        normalized.append(word.lower())
    return " ".join(normalized)
''',
        },
    },
    "mazelib": {
        "summary": "A tiny maze map with dead-end counting utilities.",
        "buggy_function": "open_neighbors",
        "files": {
            "README.md": README.format(
                name="mazelib",
                summary="A tiny maze map with dead-end counting utilities.",
            ),
            "mazelib/__init__.py": '''"""Small maze map and solver helpers."""
''',
            "mazelib/maze.py": '''"""Maze map loaded from a list of strings."""

WALL = "#"


class Maze:
    """A rectangular maze; '#' is a wall and every other cell is open."""

    def __init__(self, rows):
        self.rows = [list(row) for row in rows]
        self.height = len(self.rows)
        self.width = len(self.rows[0]) if self.rows else 0

    def is_open(self, row, col):
        """Return True when (row, col) is inside the maze and not a wall."""
        if not 0 <= row < self.height:
            return False
        if not 0 <= col < self.width:
            return False
        return self.rows[row][col] != WALL

    def find(self, marker):
        """Return the first (row, col) holding marker, or None."""
        for row_index, row in enumerate(self.rows):
            for col_index, cell in enumerate(row):
                if cell == marker:
                    return row_index, col_index
        return None
''',
            "mazelib/solver.py": '''"""Neighbour counting and dead-end detection for a Maze."""

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def open_neighbors(maze, row, col):
    """Return how many orthogonal neighbours of (row, col) are open."""
    count = 0
    for delta_row, delta_col in DIRECTIONS:
        next_row = row + delta_row
        next_col = col + delta_col
        if 0 <= next_row < maze.height and 0 <= next_col < maze.width:
            if maze.rows[next_row][next_col] == "#":
                continue
        count += 1
    return count


def dead_end_count(maze):
    """Count open cells with exactly one open orthogonal neighbour."""
    total = 0
    for row in range(maze.height):
        for col in range(maze.width):
            if maze.is_open(row, col) and open_neighbors(maze, row, col) == 1:
                total += 1
    return total
''',
            "tests/test_maze.py": '''from mazelib.maze import Maze


def test_is_open_respects_walls_and_bounds():
    maze = Maze(["..#", "..."])
    assert maze.is_open(0, 0) is True
    assert maze.is_open(0, 2) is False
    assert maze.is_open(-1, 0) is False
    assert maze.is_open(2, 0) is False


def test_find_returns_first_marker():
    maze = Maze([".S.", "..."])
    assert maze.find("S") == (0, 1)
    assert maze.find("X") is None
''',
            "tests/test_solver.py": '''from mazelib.maze import Maze
from mazelib.solver import dead_end_count, open_neighbors


def test_single_exit_cells_on_border_rows():
    maze = Maze([
        "###.#",
        "#...#",
        "#.#.#",
        "#...#",
        "###.#",
    ])
    assert dead_end_count(maze) == 2


def test_narrow_corridor_ends():
    maze = Maze([
        "##.##",
        "##.##",
        "#####",
    ])
    assert dead_end_count(maze) == 2


def test_interior_open_cell_neighbour_count():
    maze = Maze(["###", "#.#", "###"])
    assert open_neighbors(maze, 1, 1) == 0
''',
        },
        "fixed": {
            "mazelib/solver.py": '''"""Neighbour counting and dead-end detection for a Maze."""

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def open_neighbors(maze, row, col):
    """Return how many orthogonal neighbours of (row, col) are open."""
    count = 0
    for delta_row, delta_col in DIRECTIONS:
        next_row = row + delta_row
        next_col = col + delta_col
        if not 0 <= next_row < maze.height:
            continue
        if not 0 <= next_col < maze.width:
            continue
        if maze.rows[next_row][next_col] == "#":
            continue
        count += 1
    return count


def dead_end_count(maze):
    """Count open cells with exactly one open orthogonal neighbour."""
    total = 0
    for row in range(maze.height):
        for col in range(maze.width):
            if maze.is_open(row, col) and open_neighbors(maze, row, col) == 1:
                total += 1
    return total
''',
        },
    },
}

BUGS = {
    "bankkit": (
        "`transfer_fee` keeps adding a fee for every tier the amount clears "
        "instead of stopping at the first matching tier, so 7500 is charged "
        "225 cents instead of 75 and 12000 is charged 360 instead of 0. Fix: "
        "return the first matching tier's fee."
    ),
    "textpipe": (
        "`normalize` lowercases only the first word and leaves later words "
        "with their original case, so tokenization returns mixed-case tokens. "
        "Fix: lowercase every word in the loop."
    ),
    "mazelib": (
        "`open_neighbors` counts out-of-bounds positions as open, so border "
        "cells appear to have extra neighbours and `dead_end_count` misses "
        "dead ends on the edge. Fix: skip out-of-bounds neighbours before "
        "counting."
    ),
}

NAMING = {
    "bankkit": True,
    "textpipe": True,
    "mazelib": False,
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(V55).as_posix()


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


def main() -> int:
    V55.mkdir(parents=True, exist_ok=True)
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

        work = Path(tempfile.mkdtemp(prefix=f"v55_{name}_"))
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
        function = task["buggy_function"]
        include = any(function in node for node in original["failed_tests"])
        naming_ok = (include == NAMING[name])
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
            "buggy_function": function,
            "failing_names_include_function": include,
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
              f"include_fn={include} orig={original['tail']!r} "
              f"fixed={fixed_run['tail']!r} ok={ok}", flush=True)

    repo_files = sorted(p for p in REPOS.rglob("*") if p.is_file())
    fixed_files = sorted(p for p in FIXED.rglob("*") if p.is_file())
    task_bundle = bundle_sha(repo_files)
    verification["task_bundle_sha256"] = task_bundle
    verification["repo_file_count"] = len(repo_files)
    verification["fixed_file_count"] = len(fixed_files)
    write_text(V55 / "verification.json",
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
        "# v55 repo-level formatter holdout",
        "",
        "Status: tasks and local verification are frozen. No GPU, no model",
        "runs, no training, no commit, and no Terminal-Bench data read or",
        "used. These repos are evaluation inputs for a repo-repair formatter,",
        "not training data.",
        "",
        "## Layout",
        "",
        "```",
        "data/terminal_tool_v55/",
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
        "cd data/terminal_tool_v55/repos/<repo>",
        "python -m pytest -q",
        "```",
        "",
        "## Bugs",
        "",
    ]
    for name in TASKS:
        plan += [f"- `{name}` (`{TASKS[name]['buggy_function']}`): {BUGS[name]}"]
    plan += [
        "",
        "## Test naming rule",
        "",
        "- `bankkit` and `textpipe`: at least one failing node id contains",
        "  the buggy function name (`bankkit` has two, `textpipe` has one),",
        "  so the target is visible from the test names.",
        "- `mazelib`: failing node ids deliberately do not contain",
        "  `open_neighbors` or `dead_end_count`; the traceback is needed.",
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
    plan += [
        "",
        "### Failing node ids",
        "",
    ]
    for entry in verification["repos"]:
        plan.append(f"- `{entry['repo']}`: "
                    + ", ".join(f"`{node}`"
                                for node in entry["original"]["failed_tests"]))
    plan += [
        "",
        "- original: `python -m pytest -q` -> exit 1, 2-3 failing tests",
        "- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0",
        "- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in",
        "  `repos/`, sorted by path relative to `data/terminal_tool_v55`",
        f"- bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v55/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "",
    ]
    write_text(V55 / "PLAN.md", "\n".join(plan))

    print(json.dumps({
        "repos": len(TASKS),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "verification": rel(V55 / "verification.json"),
        "plan": rel(V55 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
