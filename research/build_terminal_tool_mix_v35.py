"""v35: oversampled cat/heredoc terminal tool-use mix with fresh validation."""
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
    "matrix_transpose": {
        "prompt": ("Fix matrix_transpose in buggy.py so all tests in "
                   "test_buggy.py pass."),
        "fixed": '''def matrix_transpose(matrix):
    """Return the transpose of a rectangular matrix."""
    if not matrix:
        return []
    return [list(row) for row in zip(*matrix)]
''',
        "buggy": '''def matrix_transpose(matrix):
    """Return the transpose of a rectangular matrix."""
    return [list(row) for row in matrix]
''',
        "tests": '''from buggy import matrix_transpose


def test_square():
    assert matrix_transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]


def test_rectangular():
    assert matrix_transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]
''',
    },
    "word_freq": {
        "prompt": ("Fix word_freq in buggy.py so all tests in test_buggy.py "
                   "pass."),
        "fixed": '''def word_freq(text):
    """Count lowercase words in text."""
    counts = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts
''',
        "buggy": '''def word_freq(text):
    """Count lowercase words in text."""
    counts = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return counts
''',
        "tests": '''from buggy import word_freq


def test_counts_repeats():
    assert word_freq("the cat the dog") == {"the": 2, "cat": 1, "dog": 1}


def test_case_insensitive():
    assert word_freq("Atom atom ATOM") == {"atom": 3}
''',
    },
}

VAL_SHELL = [
    {"id": "sha256-check", "prompt": "Compute the SHA-256 checksum of release.tar.",
     "steps": [("ls -la", "release.tar  NOTES.md"),
               ("sha256sum release.tar",
                "9f2c46d0f8b1c3a7e5d4b6a8c0e2f4d6  release.tar")]},
    {"id": "head-access", "prompt": "Show the first 3 lines of access.log.",
     "steps": [("ls -la", "access.log  error.log"),
               ("head -n 3 access.log",
                "GET / 200\\nGET /health 200\\nPOST /login 401")]},
    {"id": "bytes-data", "prompt": "Show the size of data.bin in bytes.",
     "steps": [("ls -l data.bin", "-rw-r--r-- 1 user user 20480 data.bin"),
               ("wc -c data.bin", "20480 data.bin")]},
    {"id": "grep-failed", "prompt": "Count the failed requests in events.log.",
     "steps": [("ls -la", "events.log  README.md"),
               ("grep -c 'status=failed' events.log", "4")]},
]

FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)
HEREDOC = "cat > buggy.py <<'PY'"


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


def prior_task_names() -> set[str]:
    names: set[str] = set()
    for version in ("v33", "v34"):
        path = ROOT / "data" / f"terminal_tool_{version}" / "manifest.json"
        if not path.is_file():
            continue
        tasks = json.loads(path.read_text(encoding="utf-8")).get("tasks", {})
        for values in tasks.values():
            names.update(values)
    return names


def verify(rows: list[dict], label: str, *, terminal_only: bool) -> int:
    terminal = 0
    for row in rows:
        if "terminal-bench" in json.dumps(row).lower():
            raise SystemExit(f"{label}: forbidden benchmark string")
        if row.get("source") != "terminal_tool":
            if terminal_only:
                raise SystemExit(f"{label}: non-terminal row in validation")
            continue
        terminal += 1
        if len(row["messages"]) != 2:
            raise SystemExit(f"{label}: malformed terminal row")
        command = parse_fenced(row["messages"][1]["content"])
        if command is None:
            raise SystemExit(f"{label}: not exactly one fenced command")
    return terminal


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(
        ROOT / "data" / "terminal_tool_v35"))
    parser.add_argument("--replay-each", type=int, default=20)
    parser.add_argument("--small-rows", type=int, default=80)
    parser.add_argument("--oversample-copies", type=int, default=3)
    args = parser.parse_args(argv)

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
    clashes = sorted(set(validation_names) & (prior | set(train_names)))
    if clashes:
        raise SystemExit(f"validation task names not fresh: {clashes}")

    terminal_train = verify(train, "train", terminal_only=False)
    terminal_validation = verify(validation, "validation", terminal_only=True)
    if terminal_validation != len(validation):
        raise SystemExit("validation must be terminal_tool only")
    if terminal_validation != (8 * len(VALIDATION_CODE)
                               + 3 * len(VAL_SHELL)):
        raise SystemExit("unexpected validation row count")

    out = Path(args.out_dir)
    train_path = out / "train_mix.jsonl"
    val_path = out / "validation.jsonl"
    train_sha = write_jsonl(train_path, train)
    val_sha = write_jsonl(val_path, validation)
    manifest = {
        "train": {"path": "data/terminal_tool_v35/train_mix.jsonl",
                  "rows": len(train), "sha256": train_sha},
        "validation": {"path": "data/terminal_tool_v35/validation.jsonl",
                       "rows": len(validation), "sha256": val_sha},
        "terminal_train_rows": terminal_train,
        "terminal_validation_rows": terminal_validation,
        "replay_each": args.replay_each,
        "replay_rows": replay_rows,
        "small_rows": sum(1 for row in train
                          if row["source"] == "small_tool"),
        "oversample_copies": args.oversample_copies,
        "tasks": {
            "train_code": train_names[:len(TRAIN_CODE)
                                      + len(EMBEDDED_TRAIN_CODE)],
            "train_shell": [task["id"] for task in SHELL_TASKS],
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
