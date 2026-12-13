"""v36: teacher-written recovery pairs plus a fresh validation split."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.tool_adapter_v26_dates import SMALL_TOOLS  # noqa: E402

SYSTEM = """You are Atom Zero, a terminal agent.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect files and run tests before editing. When the task is complete, run:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Never use placeholders such as "$@" or "<path>";
use discovered real paths."""

CODE_TASKS = {
    "chunk_list": ("range(0, len(items), size)", "range(0, len(items), size + 1)"),
    "count_vowels": ("text.lower()", "text"),
    "flatten_once": ("result.extend(item)", "result.append(item)"),
    "merge_intervals": ("max(merged[-1][1], end)", "end"),
    "normalize_whitespace": ('" ".join(text.split())', "text.strip()"),
}
TRAIN_CODE = ("chunk_list", "count_vowels", "flatten_once", "merge_intervals",
              "normalize_whitespace")

EMBEDDED_TRAIN_CODE = {
    "dedupe_preserve": {
        "prompt": ("Fix dedupe_preserve so it removes duplicates while keeping "
                   "first-seen order."),
        "fixed": '''def dedupe_preserve(items):
    """Remove duplicates while keeping first-seen order."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
''',
        "buggy": '''def dedupe_preserve(items):
    """Remove duplicates while keeping first-seen order."""
    return list(set(items))
''',
        "tests": '''from buggy import dedupe_preserve


def test_keeps_order():
    assert dedupe_preserve([3, 1, 3, 2, 1]) == [3, 1, 2]


def test_all_duplicates():
    assert dedupe_preserve(["a", "a", "a"]) == ["a"]
''',
    },
    "title_case": {
        "prompt": ("Fix title_case so it capitalizes each word and lowercases "
                   "the rest."),
        "fixed": '''def title_case(text):
    """Capitalize each word; lowercase every other character."""
    return " ".join(word[:1].upper() + word[1:].lower()
                    for word in text.split())
''',
        "buggy": '''def title_case(text):
    """Capitalize each word; lowercase every other character."""
    return text.upper()
''',
        "tests": '''from buggy import title_case


def test_mixed_words():
    assert title_case("hello WORLD") == "Hello World"


def test_single_word():
    assert title_case("atom") == "Atom"
''',
    },
    "safe_divide": {
        "prompt": ("Fix safe_divide so it returns None when the denominator "
                   "is zero."),
        "fixed": '''def safe_divide(a, b):
    """Divide a by b, returning None when b is zero."""
    if b == 0:
        return None
    return a / b
''',
        "buggy": '''def safe_divide(a, b):
    """Divide a by b, returning None when b is zero."""
    return a / b
''',
        "tests": '''from buggy import safe_divide


def test_divides():
    assert safe_divide(10, 4) == 2.5


def test_zero_returns_none():
    assert safe_divide(3, 0) is None
''',
    },
    "rotate_left": {
        "prompt": ("Fix rotate_left so it rotates a list left by k positions "
                   "and wraps around."),
        "fixed": '''def rotate_left(items, k):
    """Rotate items left by k positions, wrapping around."""
    if not items:
        return []
    k %= len(items)
    return items[k:] + items[:k]
''',
        "buggy": '''def rotate_left(items, k):
    """Rotate items left by k positions, wrapping around."""
    return items[k:] + items[:k]
''',
        "tests": '''from buggy import rotate_left


def test_shift_two():
    assert rotate_left([1, 2, 3, 4, 5], 2) == [3, 4, 5, 1, 2]


def test_shift_longer_than_list():
    assert rotate_left([1, 2, 3], 4) == [2, 3, 1]


def test_empty():
    assert rotate_left([], 3) == []
''',
    },
    "roman_to_int": {
        "prompt": ("Fix roman_to_int so it converts a Roman numeral using "
                   "subtractive notation."),
        "fixed": '''def roman_to_int(text):
    """Convert a Roman numeral to an integer."""
    values = {"I": 1, "V": 5, "X": 10, "L": 50,
              "C": 100, "D": 500, "M": 1000}
    total = 0
    for index, char in enumerate(text):
        value = values[char]
        if index + 1 < len(text) and values[text[index + 1]] > value:
            total -= value
        else:
            total += value
    return total
''',
        "buggy": '''def roman_to_int(text):
    """Convert a Roman numeral to an integer."""
    values = {"I": 1, "V": 5, "X": 10, "L": 50,
              "C": 100, "D": 500, "M": 1000}
    return sum(values[char] for char in text)
''',
        "tests": '''from buggy import roman_to_int


def test_simple():
    assert roman_to_int("III") == 3


def test_subtractive():
    assert roman_to_int("IX") == 9


def test_long():
    assert roman_to_int("MCMXCIV") == 1994
''',
    },
}

SHELL_TASKS = [
    {"id": "log-errors", "prompt": "Count how many lines in app.log contain ERROR.",
     "steps": [("ls -la", "app.log  config.ini  README.md"),
               ("grep -c ERROR app.log", "7")]},
    {"id": "config-timeout", "prompt": "Read the timeout value from config.ini.",
     "steps": [("ls -la", "config.ini  app.log"),
               ("grep '^timeout=' config.ini", "timeout=30")]},
    {"id": "csv-total", "prompt": "Sum the amount column in sales.csv and print the total.",
     "steps": [("cat sales.csv", "id,amount\\n1,10\\n2,32\\n3,5"),
               ("python -c \"import csv;print(sum(int(r['amount']) for r in "
                "csv.DictReader(open('sales.csv'))))\"", "47")]},
    {"id": "unique-names", "prompt": "Print the unique names in names.txt, sorted.",
     "steps": [("cat names.txt", "zoe\\nann\\nzoe\\nbob"),
               ("sort -u names.txt", "ann\\nbob\\nzoe")]},
    {"id": "large-files", "prompt": "List regular files larger than 1 MB.",
     "steps": [("find . -type f -size +1M", "./model.pt")]},
    {"id": "tar-list", "prompt": "List the files inside archive.tar.",
     "steps": [("ls -la", "archive.tar  README.md"),
               ("tar -tf archive.tar", "src/\\nsrc/main.py\\nREADME.md")]},
    {"id": "chmod-script", "prompt": "Make run.sh executable and show its permissions.",
     "steps": [("ls -la", "-rw-r--r-- run.sh"),
               ("chmod +x run.sh", ""),
               ("ls -l run.sh", "-rwxr-xr-x run.sh")]},
    {"id": "git-status", "prompt": "Show the working tree status.",
     "steps": [("git status --short", " M app.py")]},
    {"id": "count-lines", "prompt": "Count the lines in main.py.",
     "steps": [("ls", "main.py  test_main.py"),
               ("wc -l main.py", "42 main.py")]},
]

VALIDATION_CODE = {
    "binary_gcd": {
        "prompt": ("Fix binary_gcd in buggy.py so all tests in "
                   "test_buggy.py pass."),
        "fixed": '''def binary_gcd(a, b):
    """Return the greatest common divisor of a and b."""
    a, b = abs(a), abs(b)
    if a == 0:
        return b
    if b == 0:
        return a
    shift = 0
    while ((a | b) & 1) == 0:
        a >>= 1
        b >>= 1
        shift += 1
    while (a & 1) == 0:
        a >>= 1
    while b:
        while (b & 1) == 0:
            b >>= 1
        if a > b:
            a, b = b, a
        b -= a
    return a << shift
''',
        "buggy": '''def binary_gcd(a, b):
    """Return the greatest common divisor of a and b."""
    return a if b == 0 else b
''',
        "tests": '''from buggy import binary_gcd


def test_even_pair():
    assert binary_gcd(12, 18) == 6


def test_coprime():
    assert binary_gcd(17, 5) == 1


def test_zero():
    assert binary_gcd(0, 9) == 9
''',
    },
    "caesar_shift": {
        "prompt": ("Fix caesar_shift in buggy.py so all tests in "
                   "test_buggy.py pass."),
        "fixed": '''def caesar_shift(text, shift):
    """Shift lowercase ASCII letters by shift positions, wrapping at z."""
    result = []
    for char in text:
        if "a" <= char <= "z":
            offset = (ord(char) - ord("a") + shift) % 26
            result.append(chr(offset + ord("a")))
        else:
            result.append(char)
    return "".join(result)
''',
        "buggy": '''def caesar_shift(text, shift):
    """Shift lowercase ASCII letters by shift positions, wrapping at z."""
    return text
''',
        "tests": '''from buggy import caesar_shift


def test_shift_forward():
    assert caesar_shift("abc", 3) == "def"


def test_wrap_around():
    assert caesar_shift("xyz", 3) == "abc"


def test_keep_other_characters():
    assert caesar_shift("a b!", 1) == "b c!"
''',
    },
}

VAL_SHELL = [
    {"id": "log-levels", "prompt": "Show the unique log levels in service.log.",
     "steps": [("ls -la", "service.log  README.md"),
               ("awk '{print $2}' service.log | sort -u",
                "ERROR\\nINFO\\nWARN")]},
    {"id": "py-files", "prompt": "List every Python file under the project directory.",
     "steps": [("ls -la", "src  tests  README.md"),
               ("find . -name '*.py'",
                "./src/app.py\\n./tests/test_app.py")]},
    {"id": "env-home", "prompt": "Print the value of the HOME environment variable.",
     "steps": [("ls -la", "README.md  app.py"),
               ("printenv HOME", "/home/atom")]},
    {"id": "last-lines", "prompt": "Show the last 5 lines of deploy.log.",
     "steps": [("ls -la", "deploy.log  NOTES.md"),
               ("tail -n 5 deploy.log",
                "build ok\\nupload ok\\nhealth ok\\nrelease ok\\ndone")]},
]

FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)
HEREDOC = "cat > buggy.py <<'PY'"
TERMINAL_SOURCES = ("terminal_tool", "terminal_tool_teacher")


def fenced(command: str) -> str:
    return f"```bash\n{command}\n```"


def make_step(prompt: str, history: list[tuple[str, str]],
              command: str) -> dict:
    text = SYSTEM + "\n\nTask:\n" + prompt
    if history:
        text += "\n\nPrevious steps:\n" + "\n\n".join(
            f"Command:\n{c}\nOutput:\n{o}" for c, o in history)
    text += "\n\nAssistant:"
    return {"messages": [{"role": "user", "content": text},
                         {"role": "assistant", "content": fenced(command)}],
            "source": "terminal_tool"}


def parse_fenced(text: str) -> str | None:
    matches = FENCE.findall(text)
    if len(matches) != 1:
        return None
    stripped = text.strip()
    if not stripped.startswith("```") or not stripped.endswith("```"):
        return None
    command = matches[0].strip()
    return command or None


def code_steps(fixed: str, buggy: str, tests: str) -> list[tuple[str, str]]:
    passing = f"{HEREDOC}\n{fixed.rstrip()}\nPY"
    steps = [
        ("ls -la", "buggy.py  test_buggy.py"),
        ("cat buggy.py", buggy.strip()),
        ("cat test_buggy.py", tests.strip()),
        ("python test_buggy.py", ""),
        ("python -m pytest test_buggy.py -q", "1 failed, 1 passed in 0.05s"),
        (passing, ""),
        ("python -m pytest test_buggy.py -q", "2 passed in 0.05s"),
        ("echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT", ""),
    ]
    commands = [command for command, _ in steps]
    for required in ("cat buggy.py", "cat test_buggy.py"):
        if required not in commands:
            raise SystemExit(f"missing required command: {required}")
    index = commands.index("python test_buggy.py")
    if commands[index + 1] != "python -m pytest test_buggy.py -q":
        raise SystemExit("missing recovery turn after wrong python command")
    if commands.index(passing) != index + 2:
        raise SystemExit("heredoc edit must follow the failing pytest")
    if commands[index + 3] != "python -m pytest test_buggy.py -q":
        raise SystemExit("missing passing pytest after the heredoc edit")
    if "passed" not in steps[index + 3][1]:
        raise SystemExit("post-edit pytest must pass")
    if not any(command.startswith("cat ") for command in commands):
        raise SystemExit("code trajectory needs an explicit cat demonstration")
    return steps


def trajectory(prompt: str, steps: list[tuple[str, str]]) -> list[dict]:
    out, history = [], []
    for command, output in steps:
        out.append(make_step(prompt, list(history), command))
        history.append((command, output))
    return out


def code_trajectory(name: str) -> list[dict]:
    src = ROOT / "data" / "agent_skills" / name
    fixed = (src / "buggy.py").read_text(encoding="utf-8")
    old, new = CODE_TASKS[name]
    buggy = fixed.replace(old, new)
    if buggy == fixed:
        raise SystemExit(f"buggy replacement did not apply: {name}")
    tests = (src / "test_buggy.py").read_text(encoding="utf-8")
    prompt = json.loads((src / "skill.json").read_text(
        encoding="utf-8"))["prompt"]
    return trajectory(prompt, code_steps(fixed, buggy, tests))


def embedded_code_trajectory(task: dict) -> list[dict]:
    return trajectory(task["prompt"],
                      code_steps(task["fixed"], task["buggy"], task["tests"]))


def shell_trajectory(task: dict) -> list[dict]:
    steps = list(task["steps"])
    steps.append(("echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT", ""))
    return trajectory(task["prompt"], steps)


def is_cat_demo(row: dict) -> bool:
    command = parse_fenced(row["messages"][1]["content"]) or ""
    return command.startswith("cat ")


def oversample(rows: list[dict], copies: int) -> list[dict]:
    if copies < 1:
        raise SystemExit("oversample copies must be >= 1")
    out = []
    for row in rows:
        out.append(row)
        if row.get("source") == "terminal_tool" and is_cat_demo(row):
            for _ in range(copies - 1):
                out.append(copy.deepcopy(row))
    return out


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in rows),
                    encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def prior_task_names() -> set[str]:
    names: set[str] = set()
    for version in ("v33", "v34", "v35"):
        path = ROOT / "data" / f"terminal_tool_{version}" / "manifest.json"
        if not path.is_file():
            continue
        tasks = json.loads(path.read_text(encoding="utf-8")).get("tasks", {})
        for values in tasks.values():
            names.update(values)
    return names


def prior_validation_prompts() -> set[str]:
    prompts: set[str] = set()
    for version in ("v33", "v34", "v35"):
        path = (ROOT / "data" / f"terminal_tool_{version}"
                / "validation.jsonl")
        if not path.is_file():
            continue
        for row in read_rows(path):
            prompts.add(row["messages"][0]["content"])
    return prompts


def load_teacher_rows(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"missing teacher recovery rows: {path}")
    rows = read_rows(path)
    for row in rows:
        if row.get("source") != "terminal_tool_teacher":
            raise SystemExit("teacher row has the wrong source")
    return rows


def verify(rows: list[dict], label: str, *, terminal_only: bool) -> dict:
    counts = {"terminal_tool": 0, "terminal_tool_teacher": 0}
    for row in rows:
        if "terminal-bench" in json.dumps(row).lower():
            raise SystemExit(f"{label}: forbidden benchmark string")
        source = row.get("source")
        if source not in TERMINAL_SOURCES:
            if terminal_only:
                raise SystemExit(f"{label}: non-terminal row in validation")
            continue
        if source == "terminal_tool_teacher" and terminal_only:
            raise SystemExit(f"{label}: teacher row in validation")
        counts[source] += 1
        if len(row["messages"]) != 2:
            raise SystemExit(f"{label}: malformed terminal row")
        command = parse_fenced(row["messages"][1]["content"])
        if command is None:
            raise SystemExit(f"{label}: not exactly one fenced command")
    counts["total"] = counts["terminal_tool"] + counts["terminal_tool_teacher"]
    return counts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(
        ROOT / "data" / "terminal_tool_v36"))
    parser.add_argument("--teacher", default=str(
        ROOT / "data" / "terminal_tool_v36" / "teacher_recovery.jsonl"))
    parser.add_argument("--replay-each", type=int, default=20)
    parser.add_argument("--small-rows", type=int, default=80)
    parser.add_argument("--oversample-copies", type=int, default=3)
    args = parser.parse_args(argv)

    out = Path(args.out_dir)
    teacher_path = Path(args.teacher)
    teacher_rows = load_teacher_rows(teacher_path)
    raw_path = out / "teacher_recovery_raw.json"
    if not raw_path.is_file():
        raise SystemExit(f"missing teacher raw log: {raw_path}")
    raw_text = raw_path.read_text(encoding="utf-8")
    if "terminal-bench" in raw_text.lower():
        raise SystemExit("teacher raw log contains the forbidden string")
    raw = json.loads(raw_text)
    if raw.get("kept") != len(teacher_rows) or raw.get("states") != 16:
        raise SystemExit("teacher raw log does not match kept rows")
    teacher_names = [row.get("teacher_task") for row in teacher_rows]
    if any(not name for name in teacher_names):
        raise SystemExit("teacher row is missing its task name")
    if len(set(teacher_names)) != len(teacher_names):
        raise SystemExit("teacher task names are not unique")

    train = []
    for name in TRAIN_CODE:
        train.extend(oversample(code_trajectory(name),
                                args.oversample_copies))
    for name, task in EMBEDDED_TRAIN_CODE.items():
        train.extend(oversample(embedded_code_trajectory(task),
                                args.oversample_copies))
    for task in SHELL_TASKS:
        train.extend(oversample(shell_trajectory(task),
                                args.oversample_copies))
    train.extend(dict(row) for row in teacher_rows)

    validation = []
    for task in VALIDATION_CODE.values():
        validation.extend(embedded_code_trajectory(task))
    for task in VAL_SHELL:
        validation.extend(shell_trajectory(task))

    replay_path = (ROOT / "data" / "tool_adapter_v28_eightdomain"
                   / "train_mix.jsonl")
    replay = read_rows(replay_path)
    replay_sources = ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                      "fibonacci_tool", "factorial_tool", "prime_tool",
                      "modpow_tool")
    replay_rows = 0
    for source in replay_sources:
        selected = [row for row in replay if row["source"] == source]
        if len(selected) < args.replay_each:
            raise SystemExit(f"not enough replay rows: {source}")
        train.extend(dict(row) for row in selected[:args.replay_each])
        replay_rows += args.replay_each

    for index in range(args.small_rows):
        signature, body = SMALL_TOOLS[index % len(SMALL_TOOLS)]
        prompt = (f"Write only a Python function {signature} that does the "
                  "obvious thing indicated by its name. Return code only.")
        train.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": f"def {signature}:\n    {body}"},
        ], "source": "small_tool"})

    validation_names = (list(VALIDATION_CODE)
                        + [task["id"] for task in VAL_SHELL])
    train_names = (list(TRAIN_CODE) + list(EMBEDDED_TRAIN_CODE)
                   + [task["id"] for task in SHELL_TASKS])
    prior = prior_task_names()
    clashes = sorted(set(validation_names)
                     & (prior | set(train_names) | set(teacher_names)))
    if clashes:
        raise SystemExit(f"validation task names not fresh: {clashes}")
    stale_teacher = sorted(set(teacher_names)
                           & (prior | set(train_names) | set(validation_names)))
    if stale_teacher:
        raise SystemExit(f"teacher task names not fresh: {stale_teacher}")

    validation_prompts = {row["messages"][0]["content"]
                          for row in validation}
    if validation_prompts & prior_validation_prompts():
        raise SystemExit("validation prompts overlap a prior validation set")
    train_prompts = {row["messages"][0]["content"] for row in train}
    if validation_prompts & train_prompts:
        raise SystemExit("validation prompts overlap the training mix")

    counts = verify(train, "train", terminal_only=False)
    val_counts = verify(validation, "validation", terminal_only=True)
    if val_counts["total"] != len(validation):
        raise SystemExit("validation must be terminal_tool only")
    expected_validation = (
        sum(len(embedded_code_trajectory(task))
            for task in VALIDATION_CODE.values())
        + sum(len(shell_trajectory(task)) for task in VAL_SHELL))
    if val_counts["total"] != expected_validation:
        raise SystemExit("unexpected validation row count")
    if val_counts["total"] != 28:
        raise SystemExit("v36 validation must contain exactly 28 rows")
    if counts["terminal_tool_teacher"] != len(teacher_rows):
        raise SystemExit("teacher row count mismatch")
    if replay_rows != args.replay_each * len(replay_sources):
        raise SystemExit("replay row count mismatch")

    train_path = out / "train_mix.jsonl"
    val_path = out / "validation.jsonl"
    train_sha = write_jsonl(train_path, train)
    val_sha = write_jsonl(val_path, validation)
    manifest = {
        "train": {"path": rel(train_path), "rows": len(train),
                  "sha256": train_sha},
        "validation": {"path": rel(val_path), "rows": len(validation),
                       "sha256": val_sha},
        "terminal_train_rows": counts["terminal_tool"],
        "teacher_train_rows": counts["terminal_tool_teacher"],
        "terminal_validation_rows": val_counts["total"],
        "replay_each": args.replay_each,
        "replay_rows": replay_rows,
        "small_rows": sum(1 for row in train
                          if row["source"] == "small_tool"),
        "oversample_copies": args.oversample_copies,
        "teacher": {
            "model": raw.get("model"),
            "quantization": raw.get("quantization"),
            "decoding": raw.get("decoding"),
            "max_new_tokens": raw.get("max_new_tokens"),
            "states": raw.get("states"),
            "kept": raw.get("kept"),
            "rejected": raw.get("rejected"),
            "rows_path": rel(teacher_path),
            "rows_sha256": sha256(teacher_path),
            "raw_path": rel(raw_path),
            "raw_sha256": sha256(raw_path),
        },
        "tasks": {
            "train_code": list(TRAIN_CODE) + list(EMBEDDED_TRAIN_CODE),
            "train_shell": [task["id"] for task in SHELL_TASKS],
            "teacher_recovery": [row["teacher_task"]
                                 for row in teacher_rows],
            "validation_code": list(VALIDATION_CODE),
            "validation_shell": [task["id"] for task in VAL_SHELL],
        },
        "validation_task_names": validation_names,
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    print(json.dumps({"train_rows": len(train), "train_sha256": train_sha,
                      "validation_rows": len(validation),
                      "validation_sha256": val_sha}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
