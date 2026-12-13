"""v34: larger non-Terminal-Bench terminal tool-use mix with recovery turns."""
from __future__ import annotations

import argparse
import hashlib
import json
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
    "parse_bool": ('{"true", "yes", "1"}', '{"true", "yes"}'),
    "parse_duration": ("* 60", "* 100"),
}
TRAIN_CODE = ("chunk_list", "count_vowels", "flatten_once", "merge_intervals",
              "normalize_whitespace")
VAL_CODE = ("parse_bool", "parse_duration")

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

VAL_SHELL = [
    {"id": "word-count", "prompt": "Count the words in notes.txt.",
     "steps": [("cat notes.txt", "one two three"),
               ("wc -w notes.txt", "3 notes.txt")]},
    {"id": "json-key", "prompt": "Extract the value of the key name from meta.json.",
     "steps": [("cat meta.json", '{"name": "atom", "version": 1}'),
               ("python -c \"import json;print(json.load(open('meta.json'))"
                "['name'])\"", "atom")]},
    {"id": "disk-usage", "prompt": "Show the size of the current directory.",
     "steps": [("du -sh .", "12M\\t.")]},
    {"id": "ip-address", "prompt": "Find the IPv4 address in net.txt.",
     "steps": [("cat net.txt", "gateway=192.168.1.1"),
               ("grep -oE '([0-9]{1,3}\\\\.){3}[0-9]{1,3}' net.txt",
                "192.168.1.1")]},
]

VAL_CODE_SOURCES = {
    "is_palindrome": (
        "def is_palindrome(text):\n"
        "    cleaned = [c.lower() for c in text if c.isalnum()]\n"
        "    return cleaned == cleaned[::-1]\n",
        "def is_palindrome(text):\n"
        "    cleaned = [c.lower() for c in text if c.isalnum()]\n"
        "    return cleaned == cleaned\n",
        "from buggy import is_palindrome\n\n"
        "def test_true():\n    assert is_palindrome('A man, a plan, a canal: Panama')\n\n"
        "def test_false():\n    assert not is_palindrome('hello')\n"),
    "mean_values": (
        "def mean_values(values):\n"
        "    return sum(values) / len(values) if values else 0.0\n",
        "def mean_values(values):\n"
        "    return sum(values) / max(len(values), 1)\n",
        "from buggy import mean_values\n\n"
        "def test_mean():\n    assert mean_values([1, 2, 3]) == 2\n\n"
        "def test_empty():\n    assert mean_values([]) == 0.0\n"),
}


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


def code_trajectory(name: str) -> list[dict]:
    src = ROOT / "data" / "agent_skills" / name
    fixed = (src / "buggy.py").read_text(encoding="utf-8")
    old, new = CODE_TASKS[name]
    buggy = fixed.replace(old, new)
    prompt = json.loads((src / "skill.json").read_text(
        encoding="utf-8"))["prompt"]
    steps = [
        ("ls -la", "buggy.py  test_buggy.py"),
        ("cat buggy.py", buggy.strip()),
        ("python test_buggy.py", "python: can't open file 'test_buggy.py'"),
        ("python -m pytest test_buggy.py -q", "1 failed, 2 passed in 0.05s"),
        (f"cat > buggy.py <<'PY'\n{fixed.rstrip()}\nPY", ""),
        ("python -m pytest test_buggy.py -q", "3 passed in 0.05s"),
        ("echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT", ""),
    ]
    out, history = [], []
    for command, output in steps:
        out.append(make_step(prompt, list(history), command))
        history.append((command, output))
    return out


def val_code_trajectory(name: str) -> list[dict]:
    fixed, buggy, tests = VAL_CODE_SOURCES[name]
    prompt = f"Fix {name} in buggy.py so all tests in test_buggy.py pass."
    steps = [
        ("ls -la", "buggy.py  test_buggy.py"),
        ("cat buggy.py", buggy.strip()),
        ("cat test_buggy.py", tests.strip()),
        ("python -m pytest test_buggy.py -q", "1 failed, 1 passed"),
        (f"cat > buggy.py <<'PY'\n{fixed.rstrip()}\nPY", ""),
        ("python -m pytest test_buggy.py -q", "2 passed in 0.05s"),
        ("echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT", ""),
    ]
    out, history = [], []
    for command, output in steps:
        out.append(make_step(prompt, list(history), command))
        history.append((command, output))
    return out


def shell_trajectory(task: dict) -> list[dict]:
    out, history = [], []
    for command, output in task["steps"]:
        out.append(make_step(task["prompt"], list(history), command))
        history.append((command, output))
    out.append(make_step(task["prompt"], list(history),
                         "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"))
    return out


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in rows),
                    encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(
        ROOT / "data" / "terminal_tool_v34"))
    parser.add_argument("--replay-each", type=int, default=20)
    parser.add_argument("--small-rows", type=int, default=80)
    args = parser.parse_args(argv)

    train = []
    for name in TRAIN_CODE:
        train.extend(code_trajectory(name))
    for task in SHELL_TASKS:
        train.extend(shell_trajectory(task))
    validation = []
    for name in VAL_CODE_SOURCES:
        validation.extend(val_code_trajectory(name))
    for task in VAL_SHELL:
        validation.extend(shell_trajectory(task))

    replay = [json.loads(line) for line in
              (ROOT / "data" / "tool_adapter_v28_eightdomain"
               / "train_mix.jsonl").read_text(encoding="utf-8").splitlines()
              if line.strip()]
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                   "fibonacci_tool", "factorial_tool", "prime_tool",
                   "modpow_tool"):
        selected = [row for row in replay if row["source"] == source]
        if len(selected) < args.replay_each:
            raise SystemExit(f"not enough replay rows: {source}")
        train.extend(dict(row) for row in selected[:args.replay_each])

    for signature, body in SMALL_TOOLS:
        prompt = (f"Write only a Python function {signature} that does the "
                  "obvious thing indicated by its name. Return code only.")
        train.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": f"def {signature}:\n    {body}"},
        ], "source": "small_tool"})
    small = [row for row in train if row["source"] == "small_tool"]
    while sum(1 for row in train if row["source"] == "small_tool") < \
            args.small_rows:
        train.append(dict(small[len(train) % len(small)]))

    out = Path(args.out_dir)
    train_sha = write_jsonl(out / "train_mix.jsonl", train)
    val_sha = write_jsonl(out / "validation.jsonl", validation)
    manifest = {
        "train": {"path": "data/terminal_tool_v34/train_mix.jsonl",
                  "rows": len(train), "sha256": train_sha},
        "validation": {"path": "data/terminal_tool_v34/validation.jsonl",
                       "rows": len(validation), "sha256": val_sha},
        "terminal_train_rows": sum(1 for row in train
                                   if row["source"] == "terminal_tool"),
        "terminal_validation_rows": len(validation),
        "replay_each": args.replay_each,
        "small_rows": sum(1 for row in train if row["source"] == "small_tool"),
        "tasks": {
            "train_code": list(TRAIN_CODE),
            "validation_code": list(VAL_CODE) + list(VAL_CODE_SOURCES),
            "train_shell": [t["id"] for t in SHELL_TASKS],
            "validation_shell": [t["id"] for t in VAL_SHELL],
        },
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
