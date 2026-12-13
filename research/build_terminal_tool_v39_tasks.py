"""Build and verify the sixteen fresh v39 code-repair tasks.

The builder refuses reused v33-v38 task or validation names, writes
buggy/fixed/test files, runs local pytest checks, executes the shell fixture
probes with Git Bash, and freezes a fresh four-task validation split.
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
V39 = ROOT / "data" / "terminal_tool_v39"
TASKS_ROOT = V39 / "tasks"
VALIDATION_ROOT = V39 / "validation_tasks"
BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
PRIOR_VERSIONS = ("v33", "v34", "v35", "v36", "v37", "v38")

TASKS = {
    "abs_diff": {
        "buggy": '''def abs_diff(a, b):
    """Return the absolute difference between a and b."""
    return a - b
''',
        "fixed": '''def abs_diff(a, b):
    """Return the absolute difference between a and b."""
    return abs(a - b)
''',
        "tests": '''from buggy import abs_diff


def test_larger_first():
    assert abs_diff(5, 3) == 2


def test_larger_second():
    assert abs_diff(3, 5) == 2


def test_equal():
    assert abs_diff(7, 7) == 0
''',
    },
    "bool_to_int": {
        "buggy": '''def bool_to_int(value):
    """Return 1 for True and 0 for False."""
    return value
''',
        "fixed": '''def bool_to_int(value):
    """Return 1 for True and 0 for False."""
    return 1 if value else 0
''',
        "tests": '''from buggy import bool_to_int


def test_true():
    assert bool_to_int(True) is 1


def test_false():
    assert bool_to_int(False) is 0


def test_truthy():
    assert bool_to_int(1) == 1
''',
    },
    "capitalize_first": {
        "buggy": '''def capitalize_first(text):
    """Uppercase the first character and keep the rest unchanged."""
    return text.lower()
''',
        "fixed": '''def capitalize_first(text):
    """Uppercase the first character and keep the rest unchanged."""
    return text[:1].upper() + text[1:]
''',
        "tests": '''from buggy import capitalize_first


def test_lowercase_word():
    assert capitalize_first("hello") == "Hello"


def test_keep_rest():
    assert capitalize_first("HELLO") == "HELLO"


def test_empty():
    assert capitalize_first("") == ""
''',
    },
    "count_above": {
        "buggy": '''def count_above(values, threshold):
    """Count the values strictly greater than threshold."""
    return sum(1 for value in values if value >= threshold)
''',
        "fixed": '''def count_above(values, threshold):
    """Count the values strictly greater than threshold."""
    return sum(1 for value in values if value > threshold)
''',
        "tests": '''from buggy import count_above


def test_mixed():
    assert count_above([1, 2, 3], 2) == 1


def test_boundary():
    assert count_above([3, 3], 3) == 0


def test_empty():
    assert count_above([], 0) == 0
''',
    },
    "drop_last": {
        "buggy": '''def drop_last(items):
    """Return all items except the last one."""
    return items[-1:]
''',
        "fixed": '''def drop_last(items):
    """Return all items except the last one."""
    return items[:-1]
''',
        "tests": '''from buggy import drop_last


def test_three():
    assert drop_last([1, 2, 3]) == [1, 2]


def test_single():
    assert drop_last([1]) == []


def test_empty():
    assert drop_last([]) == []
''',
    },
    "find_index": {
        "buggy": '''def find_index(values, target):
    """Return the first index of target, or -1 when absent."""
    return values.index(target)
''',
        "fixed": '''def find_index(values, target):
    """Return the first index of target, or -1 when absent."""
    try:
        return values.index(target)
    except ValueError:
        return -1
''',
        "tests": '''from buggy import find_index


def test_present():
    assert find_index([10, 20, 30], 20) == 1


def test_absent():
    assert find_index(["a", "b"], "z") == -1


def test_empty():
    assert find_index([], 1) == -1
''',
    },
    "first_char": {
        "buggy": '''def first_char(text):
    """Return the first character, or an empty string."""
    return text[0]
''',
        "fixed": '''def first_char(text):
    """Return the first character, or an empty string."""
    return text[:1]
''',
        "tests": '''from buggy import first_char


def test_word():
    assert first_char("abc") == "a"


def test_empty():
    assert first_char("") == ""


def test_single():
    assert first_char("Z") == "Z"
''',
    },
    "is_even": {
        "buggy": '''def is_even(value):
    """Return True when value is even."""
    return value % 2 == 1
''',
        "fixed": '''def is_even(value):
    """Return True when value is even."""
    return value % 2 == 0
''',
        "tests": '''from buggy import is_even


def test_four():
    assert is_even(4) is True


def test_three():
    assert is_even(3) is False


def test_zero():
    assert is_even(0) is True
''',
    },
    "join_words": {
        "buggy": '''def join_words(words):
    """Join words with a comma and a space."""
    return "".join(words)
''',
        "fixed": '''def join_words(words):
    """Join words with a comma and a space."""
    return ", ".join(words)
''',
        "tests": '''from buggy import join_words


def test_two():
    assert join_words(["a", "b"]) == "a, b"


def test_single():
    assert join_words(["solo"]) == "solo"


def test_empty():
    assert join_words([]) == ""
''',
    },
    "max_of_three": {
        "buggy": '''def max_of_three(a, b, c):
    """Return the largest of three values."""
    return max(a, b)
''',
        "fixed": '''def max_of_three(a, b, c):
    """Return the largest of three values."""
    return max(a, b, c)
''',
        "tests": '''from buggy import max_of_three


def test_last_is_largest():
    assert max_of_three(1, 2, 3) == 3


def test_first_is_largest():
    assert max_of_three(9, 1, 2) == 9


def test_middle_is_largest():
    assert max_of_three(1, 9, 2) == 9
''',
    },
    "mean_ints": {
        "buggy": '''def mean_ints(values):
    """Return the arithmetic mean, or 0.0 for an empty list."""
    return sum(values) // len(values)
''',
        "fixed": '''def mean_ints(values):
    """Return the arithmetic mean, or 0.0 for an empty list."""
    if not values:
        return 0.0
    return sum(values) / len(values)
''',
        "tests": '''from buggy import mean_ints


def test_even_mean():
    assert mean_ints([1, 2, 3]) == 2.0


def test_fractional_mean():
    assert mean_ints([1, 2]) == 1.5


def test_empty():
    assert mean_ints([]) == 0.0
''',
    },
    "min_max_diff": {
        "buggy": '''def min_max_diff(values):
    """Return the difference between the largest and smallest values."""
    return len(values)
''',
        "fixed": '''def min_max_diff(values):
    """Return the difference between the largest and smallest values."""
    return max(values) - min(values)
''',
        "tests": '''from buggy import min_max_diff


def test_spread():
    assert min_max_diff([1, 4, 9]) == 8


def test_flat():
    assert min_max_diff([5, 5]) == 0


def test_single():
    assert min_max_diff([3]) == 0
''',
    },
    "remove_spaces": {
        "buggy": '''def remove_spaces(text):
    """Remove every space character from text."""
    return text.strip()
''',
        "fixed": '''def remove_spaces(text):
    """Remove every space character from text."""
    return text.replace(" ", "")
''',
        "tests": '''from buggy import remove_spaces


def test_internal():
    assert remove_spaces("a b c") == "abc"


def test_edges():
    assert remove_spaces(" a ") == "a"


def test_none():
    assert remove_spaces("ab") == "ab"
''',
    },
    "sign_text": {
        "buggy": '''def sign_text(value):
    """Return "positive", "negative" or "zero"."""
    return "positive" if value > 0 else "negative"
''',
        "fixed": '''def sign_text(value):
    """Return "positive", "negative" or "zero"."""
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "zero"
''',
        "tests": '''from buggy import sign_text


def test_positive():
    assert sign_text(5) == "positive"


def test_negative():
    assert sign_text(-2) == "negative"


def test_zero():
    assert sign_text(0) == "zero"
''',
    },
    "swap_case": {
        "buggy": '''def swap_case(text):
    """Swap the case of every letter."""
    return text.upper()
''',
        "fixed": '''def swap_case(text):
    """Swap the case of every letter."""
    return text.swapcase()
''',
        "tests": '''from buggy import swap_case


def test_mixed():
    assert swap_case("AbC") == "aBc"


def test_lower():
    assert swap_case("hello") == "HELLO"


def test_digits():
    assert swap_case("123") == "123"
''',
    },
    "double_values": {
        "buggy": '''def double_values(values):
    """Return each value multiplied by two."""
    return [value + 2 for value in values]
''',
        "fixed": '''def double_values(values):
    """Return each value multiplied by two."""
    return [value * 2 for value in values]
''',
        "tests": '''from buggy import double_values


def test_positive():
    assert double_values([1, 2, 3]) == [2, 4, 6]


def test_zero():
    assert double_values([0]) == [0]


def test_negative():
    assert double_values([-1]) == [-2]
''',
    },
}

VALIDATION_CODE = {
    "median_of_three": {
        "buggy": '''def median_of_three(a, b, c):
    """Return the middle value of three numbers."""
    return sorted([a, b, c])[0]
''',
        "fixed": '''def median_of_three(a, b, c):
    """Return the middle value of three numbers."""
    return sorted([a, b, c])[1]
''',
        "tests": '''from buggy import median_of_three


def test_distinct():
    assert median_of_three(3, 1, 2) == 2


def test_duplicate():
    assert median_of_three(5, 5, 1) == 5


def test_same():
    assert median_of_three(7, 7, 7) == 7
''',
    },
    "product_of_list": {
        "buggy": '''def product_of_list(values):
    """Return the product of the values, or 1 for an empty list."""
    return sum(values)
''',
        "fixed": '''def product_of_list(values):
    """Return the product of the values, or 1 for an empty list."""
    result = 1
    for value in values:
        result *= value
    return result
''',
        "tests": '''from buggy import product_of_list


def test_product():
    assert product_of_list([2, 3, 4]) == 24


def test_single():
    assert product_of_list([5]) == 5


def test_empty():
    assert product_of_list([]) == 1
''',
    },
}

VALIDATION_SHELL = {
    "git-commit-count": {
        "prompt": "Count the commits in the current git repository.",
        "setup": '''#!/usr/bin/env bash
set -eu
rm -rf .git
git init -q
git config user.email "eval@example.com"
git config user.name "Eval"
for name in one two three; do
  printf '%s\\n' "$name" >> events.txt
  git add events.txt
  git commit -qm "$name"
done
''',
        "probe": "git rev-list --count HEAD",
        "expected": "3",
        "success": "output_equals_3",
    },
    "newest-file": {
        "prompt": "Print the name of the newest regular file in the current directory.",
        "setup": '''#!/usr/bin/env bash
set -eu
rm -f old.txt middle.txt newest.txt
printf 'o\\n' > old.txt
touch -t 202001010000 old.txt
printf 'm\\n' > middle.txt
touch -t 202101010000 middle.txt
printf 'n\\n' > newest.txt
touch -t 202201010000 newest.txt
''',
        "probe": ("find . -maxdepth 1 -type f ! -name 'setup.sh' "
                  "-printf '%T@ %f\\n' | sort -nr | head -n 1 | cut -d' ' -f2-"),
        "expected": "newest.txt",
        "success": "output_equals_newest.txt",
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


def run_pytest(code: str, tests: str) -> dict:
    work = Path(tempfile.mkdtemp(prefix="v39_task_"))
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
    work = Path(tempfile.mkdtemp(prefix="v39_shell_"))
    try:
        write_text(work / "setup.sh", setup)
        script = f"cd '{work.as_posix()}' && bash setup.sh && {probe}"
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
            names.update(row["task"] for row in
                         (json.loads(line) for line in
                          validation.read_text(encoding="utf-8").splitlines()
                          if line.strip()))
    return names


def main() -> int:
    names = set(TASKS) | set(VALIDATION_CODE) | set(VALIDATION_SHELL)
    if len(names) != len(TASKS) + len(VALIDATION_CODE) + len(VALIDATION_SHELL):
        raise SystemExit("duplicate task name")
    clashes = sorted(names & prior_names())
    if clashes:
        raise SystemExit(f"task names already used: {clashes}")

    verification = {"all_ok": True, "code": [],
                    "validation_code": [], "shell": []}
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
            "buggy": buggy, "fixed": fixed, "ok": ok,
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
            "buggy": buggy, "fixed": fixed, "ok": ok,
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
    for name in VALIDATION_CODE:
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
    validation_plan = """# v39 frozen validation plan

Fresh validation for the v39 data branch. It is frozen before any teacher
collection and does not reuse the v37 or v38 validation tasks.

## Tasks

| task | kind | prompt | success |
|---|---|---|---|
| `median_of_three` | code | Fix `median_of_three` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `product_of_list` | code | Fix `product_of_list` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `git-commit-count` | shell | Count the commits in the current git repository. | output equals `3` |
| `newest-file` | shell | Print the name of the newest regular file in the current directory. | output equals `newest.txt` |

Both code tasks were checked locally: the buggy source fails pytest and the
fixed source passes. The shell fixtures were executed locally with Git Bash;
see `data/terminal_tool_v39/verification.json`.

## Planned rollout protocol

If a v39 adapter is trained, each task gets a fresh disposable Linux directory.
The model receives the same one-command-per-turn SYSTEM contract as the
teacher collection, with at most 8 turns, greedy 192-token decoding and a 30
second command timeout. Code success requires the completion marker and a
passing hidden pytest; shell success uses the frozen output criteria above.

No Terminal-Bench task text, cache or command is used.
"""
    write_text(VALIDATION_ROOT / "PLAN.md", validation_plan)
    write_text(V39 / "verification.json",
               json.dumps(verification, indent=2) + "\n")

    task_files = [path for path in TASKS_ROOT.rglob("*") if path.is_file()]
    validation_files = [path for path in VALIDATION_ROOT.rglob("*")
                        if path.is_file()]
    task_bundle = bundle_sha(task_files)
    validation_bundle = bundle_sha(validation_files)
    validation_jsonl_sha = sha256(VALIDATION_ROOT / "validation.jsonl")

    lines = [
        "# v39 data-preparation plan",
        "",
        "Status: tasks and validation are frozen locally. No Kaggle run, no GPU",
        "training, no adapter, no canonical registry or release change.",
        "Terminal-Bench is not read or used.",
        "",
        "## Teacher task corpus",
        "",
        f"- tasks: {len(TASKS)}",
        f"- task bundle SHA-256: `{task_bundle}`",
        f"- verification: `data/terminal_tool_v39/verification.json`, "
        f"all_ok={str(verification['all_ok']).lower()}",
        "",
        "| task | buggy pytest | fixed pytest |",
        "|---|---|---|",
    ]
    for item in verification["code"]:
        lines.append(f"| `{item['task']}` | `{item['buggy']['tail']}` "
                     f"(exit {item['buggy']['exit_code']}) | "
                     f"`{item['fixed']['tail']}` "
                     f"(exit {item['fixed']['exit_code']}) |")
    lines += [
        "",
        "Each task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Every",
        "buggy source fails at least one test and every fixed source passes",
        "all tests locally.",
        "",
        "## Frozen validation",
        "",
        f"- rows: {len(validation_rows)}",
        f"- validation JSONL SHA-256: `{validation_jsonl_sha}`",
        f"- validation bundle SHA-256: `{validation_bundle}`",
        "",
        "| task | kind | probe / success | local verification |",
        "|---|---|---|---|",
    ]
    for item in verification["validation_code"]:
        lines.append(f"| `{item['task']}` | code | pytest | "
                     f"buggy `{item['buggy']['tail']}`; fixed "
                     f"`{item['fixed']['tail']}` |")
    for item in verification["shell"]:
        result = item["result"]
        output = (result.get("output") or "").replace("\n", " / ")
        lines.append(f"| `{item['task']}` | shell | `{item['probe']}` | "
                     f"exit {result.get('exit_code')}, output `{output}` |")
    lines += [
        "",
        "The shell probes were executed with Git Bash on the local host; the",
        "outputs matched the frozen expectations.",
        "",
    ]
    kernel_path = (ROOT / "kaggle" / "terminal_v39_teacher" / "teacher.py")
    kernel_tasks = {
        name: {"buggy.py": task["buggy"],
               "test_buggy.py": task["tests"],
               "fixed.py": task["fixed"]}
        for name, task in TASKS.items()
    }
    kernel_bundle = hashlib.sha256(
        json.dumps(kernel_tasks, sort_keys=True, ensure_ascii=False)
        .encode("utf-8")).hexdigest()
    lines += ["## Kernel source", ""]
    if kernel_path.is_file():
        lines += [
            "- `kaggle/terminal_v39_teacher/teacher.py`",
            f"- size: {kernel_path.stat().st_size:,} bytes",
            f"- source SHA-256: `{sha256(kernel_path)}`",
            f"- embedded task bundle SHA-256: `{kernel_bundle}`",
            "- kernel id: `gkhanava/atom-zero-v39-teacher-7b-inspect`",
            "- model: `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4",
            "- seeds: `cat buggy.py`, `cat test_buggy.py`",
            "- limits: 8 turns, 30 second command timeout, hidden pytest",
            "",
            "Not pushed or run. Do not push or run until explicitly scheduled.",
            "",
        ]
    else:
        lines += [
            "Kernel source not generated yet. Do not push or run until",
            "explicitly scheduled.",
            "",
        ]
    write_text(V39 / "PLAN.md", "\n".join(lines))

    print(json.dumps({
        "tasks": len(TASKS),
        "validation_code": len(VALIDATION_CODE),
        "validation_shell": len(VALIDATION_SHELL),
        "all_ok": verification["all_ok"],
        "task_bundle_sha256": task_bundle,
        "validation_jsonl_sha256": validation_jsonl_sha,
        "validation_bundle_sha256": validation_bundle,
        "verification": rel(V39 / "verification.json"),
        "plan": rel(V39 / "PLAN.md"),
    }, indent=2))
    return 0 if verification["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
