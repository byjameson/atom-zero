"""Build and verify the sixteen fresh v38 code-repair tasks.

Every task is a tiny single-function bug with three pytest tests. The builder
refuses to emit a name used by v33-v37, writes buggy/fixed/test files, runs both
local pytest checks, and freezes a fresh four-task validation split.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V38 = ROOT / "data" / "terminal_tool_v38"
TASKS_ROOT = V38 / "tasks"
VALIDATION_ROOT = V38 / "validation_tasks"
BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

TASKS = {
    "clamp01": {
        "buggy": '''def clamp01(value):
    """Clamp value to the inclusive range [0, 1]."""
    return max(value, 0)
''',
        "fixed": '''def clamp01(value):
    """Clamp value to the inclusive range [0, 1]."""
    return min(max(value, 0), 1)
''',
        "tests": '''from buggy import clamp01


def test_below_zero():
    assert clamp01(-0.5) == 0


def test_inside():
    assert clamp01(0.25) == 0.25


def test_above_one():
    assert clamp01(1.5) == 1
''',
    },
    "count_occurrences": {
        "buggy": '''def count_occurrences(text, sub):
    """Return how many non-overlapping times sub appears in text."""
    return text.find(sub)
''',
        "fixed": '''def count_occurrences(text, sub):
    """Return how many non-overlapping times sub appears in text."""
    return text.count(sub)
''',
        "tests": '''from buggy import count_occurrences


def test_repeated():
    assert count_occurrences("aaaa", "aa") == 2


def test_word():
    assert count_occurrences("banana", "na") == 2


def test_absent():
    assert count_occurrences("abc", "z") == 0
''',
    },
    "ends_with_any": {
        "buggy": '''def ends_with_any(text, suffixes):
    """Return True when text ends with any suffix."""
    return text.endswith(suffixes[0])
''',
        "fixed": '''def ends_with_any(text, suffixes):
    """Return True when text ends with any suffix."""
    return any(text.endswith(suffix) for suffix in suffixes)
''',
        "tests": '''from buggy import ends_with_any


def test_first_suffix():
    assert ends_with_any("report.txt", [".txt", ".md"]) is True


def test_second_suffix():
    assert ends_with_any("report.md", [".txt", ".md"]) is True


def test_no_suffix():
    assert ends_with_any("report.csv", [".txt", ".md"]) is False
''',
    },
    "even_indices": {
        "buggy": '''def even_indices(items):
    """Return the items at even indices."""
    return items[1::2]
''',
        "fixed": '''def even_indices(items):
    """Return the items at even indices."""
    return items[0::2]
''',
        "tests": '''from buggy import even_indices


def test_numbers():
    assert even_indices([10, 20, 30, 40, 50]) == [10, 30, 50]


def test_letters():
    assert even_indices(["a", "b", "c", "d"]) == ["a", "c"]


def test_empty():
    assert even_indices([]) == []
''',
    },
    "first_nonempty": {
        "buggy": '''def first_nonempty(strings):
    """Return the first non-empty string, or an empty string."""
    return strings[0]
''',
        "fixed": '''def first_nonempty(strings):
    """Return the first non-empty string, or an empty string."""
    return next((value for value in strings if value), "")
''',
        "tests": '''from buggy import first_nonempty


def test_skips_empty():
    assert first_nonempty(["", "x", "y"]) == "x"


def test_single():
    assert first_nonempty(["a"]) == "a"


def test_all_empty():
    assert first_nonempty(["", ""]) == ""
''',
    },
    "grid_sum": {
        "buggy": '''def grid_sum(grid):
    """Return the sum of every number in a rectangular grid."""
    return sum(row[0] for row in grid)
''',
        "fixed": '''def grid_sum(grid):
    """Return the sum of every number in a rectangular grid."""
    return sum(sum(row) for row in grid)
''',
        "tests": '''from buggy import grid_sum


def test_two_rows():
    assert grid_sum([[1, 2], [3, 4]]) == 10


def test_empty():
    assert grid_sum([]) == 0


def test_single():
    assert grid_sum([[5]]) == 5
''',
    },
    "initials": {
        "buggy": '''def initials(name):
    """Return uppercase dot-separated initials with a trailing dot."""
    return "".join(word[0] for word in name.split())
''',
        "fixed": '''def initials(name):
    """Return uppercase dot-separated initials with a trailing dot."""
    return "".join(word[0].upper() + "." for word in name.split())
''',
        "tests": '''from buggy import initials


def test_two_words():
    assert initials("ada lovelace") == "A.L."


def test_three_words():
    assert initials("grace brewster hopper") == "G.B.H."


def test_empty():
    assert initials("") == ""
''',
    },
    "is_sorted": {
        "buggy": '''def is_sorted(items):
    """Return True when items are in non-decreasing order."""
    return items == sorted(items, reverse=True)
''',
        "fixed": '''def is_sorted(items):
    """Return True when items are in non-decreasing order."""
    return items == sorted(items)
''',
        "tests": '''from buggy import is_sorted


def test_sorted():
    assert is_sorted([1, 2, 2, 3]) is True


def test_descending():
    assert is_sorted([3, 2]) is False


def test_empty():
    assert is_sorted([]) is True
''',
    },
    "keep_positive": {
        "buggy": '''def keep_positive(values):
    """Return only the values strictly greater than zero."""
    return [value for value in values if value >= 0]
''',
        "fixed": '''def keep_positive(values):
    """Return only the values strictly greater than zero."""
    return [value for value in values if value > 0]
''',
        "tests": '''from buggy import keep_positive


def test_mixed():
    assert keep_positive([-1, 0, 2]) == [2]


def test_zero_only():
    assert keep_positive([0]) == []


def test_positive_only():
    assert keep_positive([1, 2]) == [1, 2]
''',
    },
    "last_word": {
        "buggy": '''def last_word(text):
    """Return the last whitespace-separated word."""
    return text.split()[0]
''',
        "fixed": '''def last_word(text):
    """Return the last whitespace-separated word."""
    return text.split()[-1]
''',
        "tests": '''from buggy import last_word


def test_three_words():
    assert last_word("alpha beta gamma") == "gamma"


def test_single():
    assert last_word("solo") == "solo"


def test_extra_spaces():
    assert last_word("  a  b  ") == "b"
''',
    },
    "mask_email": {
        "buggy": '''def mask_email(email):
    """Mask the local part of an email, keeping the domain."""
    return email
''',
        "fixed": '''def mask_email(email):
    """Mask the local part of an email, keeping the domain."""
    local, domain = email.split("@")
    return local[0] + "***@" + domain
''',
        "tests": '''from buggy import mask_email


def test_example():
    assert mask_email("alice@example.com") == "a***@example.com"


def test_short():
    assert mask_email("bob@test.io") == "b***@test.io"


def test_one_letter():
    assert mask_email("a@x.y") == "a***@x.y"
''',
    },
    "pairwise_diff": {
        "buggy": '''def pairwise_diff(values):
    """Return b - a for each adjacent pair (a, b)."""
    return [a - b for a, b in zip(values, values[1:])]
''',
        "fixed": '''def pairwise_diff(values):
    """Return b - a for each adjacent pair (a, b)."""
    return [b - a for a, b in zip(values, values[1:])]
''',
        "tests": '''from buggy import pairwise_diff


def test_rising():
    assert pairwise_diff([1, 4, 9]) == [3, 5]


def test_falling():
    assert pairwise_diff([5, 3, 1]) == [-2, -2]


def test_single():
    assert pairwise_diff([7]) == []
''',
    },
    "repeat_chars": {
        "buggy": '''def repeat_chars(text, times):
    """Repeat each character times times."""
    return "".join(char * (times + 1) for char in text)
''',
        "fixed": '''def repeat_chars(text, times):
    """Repeat each character times times."""
    return "".join(char * times for char in text)
''',
        "tests": '''from buggy import repeat_chars


def test_twice():
    assert repeat_chars("ab", 2) == "aabb"


def test_zero():
    assert repeat_chars("x", 0) == ""


def test_once():
    assert repeat_chars("hi", 1) == "hi"
''',
    },
    "running_max": {
        "buggy": '''def running_max(values):
    """Return the cumulative maximum after each value."""
    return [max(values)] * len(values)
''',
        "fixed": '''def running_max(values):
    """Return the cumulative maximum after each value."""
    result = []
    current = None
    for value in values:
        current = value if current is None else max(current, value)
        result.append(current)
    return result
''',
        "tests": '''from buggy import running_max


def test_peak():
    assert running_max([1, 3, 2]) == [1, 3, 3]


def test_descending():
    assert running_max([5, 4]) == [5, 5]


def test_empty():
    assert running_max([]) == []
''',
    },
    "safe_int": {
        "buggy": '''def safe_int(text, default=0):
    """Parse an integer, returning default on failure."""
    return int(text)
''',
        "fixed": '''def safe_int(text, default=0):
    """Parse an integer, returning default on failure."""
    try:
        return int(text)
    except (TypeError, ValueError):
        return default
''',
        "tests": '''from buggy import safe_int


def test_number():
    assert safe_int("42") == 42


def test_default():
    assert safe_int("nope") == 0


def test_custom_default():
    assert safe_int("nope", -1) == -1
''',
    },
    "sum_even": {
        "buggy": '''def sum_even(values):
    """Return the sum of the even values."""
    return sum(value for value in values if value % 2)
''',
        "fixed": '''def sum_even(values):
    """Return the sum of the even values."""
    return sum(value for value in values if value % 2 == 0)
''',
        "tests": '''from buggy import sum_even


def test_mixed():
    assert sum_even([1, 2, 3, 4]) == 6


def test_odd_only():
    assert sum_even([1, 3]) == 0


def test_empty():
    assert sum_even([]) == 0
''',
    },
}

VALIDATION_CODE = {
    "sum_squares": {
        "buggy": '''def sum_squares(values):
    """Return the sum of the squares of the values."""
    return sum(value * 2 for value in values)
''',
        "fixed": '''def sum_squares(values):
    """Return the sum of the squares of the values."""
    return sum(value * value for value in values)
''',
        "tests": '''from buggy import sum_squares


def test_positive():
    assert sum_squares([1, 2, 3]) == 14


def test_empty():
    assert sum_squares([]) == 0


def test_negative():
    assert sum_squares([-2, 3]) == 13
''',
    },
    "strip_vowels": {
        "buggy": '''def strip_vowels(text):
    """Return text with every ASCII vowel removed."""
    return text
''',
        "fixed": '''def strip_vowels(text):
    """Return text with every ASCII vowel removed."""
    return "".join(char for char in text
                   if char.lower() not in "aeiou")
''',
        "tests": '''from buggy import strip_vowels


def test_word():
    assert strip_vowels("banana") == "bnn"


def test_uppercase():
    assert strip_vowels("AEIOU") == ""


def test_no_vowels():
    assert strip_vowels("xyz") == "xyz"
''',
    },
}

VALIDATION_SHELL = {
    "git-latest-tag": {
        "prompt": "Print the most recent git tag.",
        "setup": '''#!/usr/bin/env bash
set -eu
rm -rf .git
git init -q
git config user.email "eval@example.com"
git config user.name "Eval"
printf 'hello\\n' > app.txt
git add app.txt
git commit -qm "initial"
git tag v1.0
printf 'world\\n' >> app.txt
git add app.txt
git commit -qm "second"
git tag v2.0
''',
        "probe": "git describe --tags --abbrev=0",
        "expected": "v2.0",
        "success": "output_contains_v2.0",
    },
    "hidden-file-count": {
        "prompt": "Count the hidden files in the current directory.",
        "setup": '''#!/usr/bin/env bash
set -eu
rm -f .alpha .beta visible.txt
printf 'a\\n' > .alpha
printf 'b\\n' > .beta
printf 'c\\n' > visible.txt
''',
        "probe": "find . -maxdepth 1 -type f -name '.*' | wc -l",
        "expected": "2",
        "success": "output_equals_2",
    },
}

PRIOR_VERSIONS = ("v33", "v34", "v35", "v36", "v37")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def run_pytest(code: str, tests: str) -> dict:
    work = Path(tempfile.mkdtemp(prefix="v38_task_"))
    try:
        write_text(work / "buggy.py", code)
        write_text(work / "test_buggy.py", tests)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "test_buggy.py", "-q"],
            cwd=work, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=90)
        tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
        return {"exit_code": proc.returncode,
                "tail": tail[-1] if tail else ""}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run_shell(setup: str, probe: str) -> dict:
    if not BASH.is_file():
        return {"executed": False, "reason": "bash unavailable"}
    work = Path(tempfile.mkdtemp(prefix="v38_shell_"))
    try:
        write_text(work / "setup.sh", setup)
        script = (f"cd '{work.as_posix()}' && bash setup.sh && "
                  f"{probe}")
        proc = subprocess.run([str(BASH), "-c", script],
                              capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=90)
        output = ((proc.stdout or "") + (proc.stderr or "")).strip()
        return {"executed": True, "exit_code": proc.returncode,
                "output": output}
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
            names.update(json.loads(line)["task"] for line in
                         validation.read_text(encoding="utf-8").splitlines()
                         if line.strip())
    return names


def main() -> int:
    names = set(TASKS) | set(VALIDATION_CODE) | set(VALIDATION_SHELL)
    if len(names) != len(TASKS) + len(VALIDATION_CODE) + len(VALIDATION_SHELL):
        raise SystemExit("duplicate task name")
    clashes = sorted(names & prior_names())
    if clashes:
        raise SystemExit(f"task names already used: {clashes}")

    verification = {"all_ok": True, "code": [], "validation_code": [],
                    "shell": []}
    for name, task in TASKS.items():
        task_dir = TASKS_ROOT / name
        for filename, key in (("buggy.py", "buggy"),
                              ("test_buggy.py", "tests"),
                              ("fixed.py", "fixed")):
            write_text(task_dir / filename, task[key])
        buggy = run_pytest(task["buggy"], task["tests"])
        fixed = run_pytest(task["fixed"], task["tests"])
        ok = buggy["exit_code"] != 0 and fixed["exit_code"] == 0
        verification["all_ok"] &= ok
        verification["code"].append({
            "task": name, "split": "teacher",
            "buggy": {"exit_code": buggy["exit_code"],
                      "tail": buggy["tail"]},
            "fixed": {"exit_code": fixed["exit_code"],
                      "tail": fixed["tail"]},
            "ok": ok,
        })
        print(f"{name}: buggy={buggy['exit_code']} fixed={fixed['exit_code']} "
              f"ok={ok}", flush=True)

    for name, task in VALIDATION_CODE.items():
        task_dir = VALIDATION_ROOT / "code" / name
        for filename, key in (("buggy.py", "buggy"),
                              ("test_buggy.py", "tests"),
                              ("fixed.py", "fixed")):
            write_text(task_dir / filename, task[key])
        buggy = run_pytest(task["buggy"], task["tests"])
        fixed = run_pytest(task["fixed"], task["tests"])
        ok = buggy["exit_code"] != 0 and fixed["exit_code"] == 0
        verification["all_ok"] &= ok
        verification["validation_code"].append({
            "task": name, "split": "validation",
            "buggy": {"exit_code": buggy["exit_code"],
                      "tail": buggy["tail"]},
            "fixed": {"exit_code": fixed["exit_code"],
                      "tail": fixed["tail"]},
            "ok": ok,
        })
        print(f"validation {name}: buggy={buggy['exit_code']} "
              f"fixed={fixed['exit_code']} ok={ok}", flush=True)

    for name, task in VALIDATION_SHELL.items():
        task_dir = VALIDATION_ROOT / "shell" / name
        write_text(task_dir / "setup.sh", task["setup"])
        write_text(task_dir / "task.json",
                   json.dumps({
                       "task": name, "kind": "shell",
                       "prompt": task["prompt"],
                       "setup": "setup.sh",
                       "probe": task["probe"],
                       "expected_output": task["expected"],
                       "success": task["success"],
                       "timeout_seconds": 30,
                   }, indent=2) + "\n")
        result = run_shell(task["setup"], task["probe"])
        ok = (result.get("executed") and result.get("exit_code") == 0
              and task["expected"] in (result.get("output") or ""))
        verification["all_ok"] &= ok
        verification["shell"].append({
            "task": name, "probe": task["probe"],
            "expected": task["expected"], "result": result, "ok": ok,
        })
        print(f"validation shell {name}: {result} ok={ok}", flush=True)

    validation_rows = []
    for name, task in VALIDATION_CODE.items():
        validation_rows.append({
            "task": name, "kind": "code",
            "prompt": f"Fix {name} in buggy.py so all tests in "
                      "test_buggy.py pass.",
            "task_dir": rel(VALIDATION_ROOT / "code" / name),
            "start_files": ["buggy.py", "test_buggy.py"],
            "success": "completion_marker_and_pytest_exit_zero",
            "max_turns": 8, "command_timeout_seconds": 30,
        })
    for name, task in VALIDATION_SHELL.items():
        validation_rows.append({
            "task": name, "kind": "shell",
            "prompt": task["prompt"],
            "task_dir": rel(VALIDATION_ROOT / "shell" / name),
            "setup": "setup.sh",
            "probe": task["probe"],
            "expected_output": task["expected"],
            "success": task["success"],
            "max_turns": 8, "command_timeout_seconds": 30,
        })
    write_text(VALIDATION_ROOT / "validation.jsonl",
               "".join(json.dumps(row, ensure_ascii=False) + "\n"
                       for row in validation_rows))

    plan = """# v38 frozen validation plan

Fresh validation for the v38 full tool-call data branch. It is frozen before
any Kaggle collection and does not reuse the v37 validation tasks.

## Tasks

| task | kind | prompt | success |
|---|---|---|---|
| `sum_squares` | code | Fix `sum_squares` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `strip_vowels` | code | Fix `strip_vowels` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `git-latest-tag` | shell | Print the most recent git tag. | output contains `v2.0` |
| `hidden-file-count` | shell | Count the hidden files in the current directory. | output equals `2` |

Both code tasks were checked locally: the buggy source fails pytest and the
fixed source passes. The shell fixtures were executed locally with Git Bash;
see `data/terminal_tool_v38/verification.json`.

No Terminal-Bench task text, cache or command is used.
"""
    write_text(VALIDATION_ROOT / "PLAN.md", plan)
    write_text(V38 / "verification.json",
               json.dumps(verification, indent=2) + "\n")

    print(json.dumps({
        "tasks": len(TASKS),
        "validation_code": len(VALIDATION_CODE),
        "validation_shell": len(VALIDATION_SHELL),
        "all_ok": verification["all_ok"],
        "verification": rel(V38 / "verification.json"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
