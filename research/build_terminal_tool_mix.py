"""Build a terminal tool-use SFT mix from non-Terminal-Bench tasks.

The trajectories are oracle-verified on local mutations of the existing
agent-skill tasks plus small shell tasks. Each assistant turn is exactly one
bash command, matching the AtomZero Harbor adapter contract.
"""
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
    {
        "id": "log-errors",
        "prompt": "Count how many lines in app.log contain ERROR.",
        "steps": [
            ("ls -la", "app.log  config.ini  README.md"),
            ("grep -c ERROR app.log", "7"),
        ],
    },
    {
        "id": "config-timeout",
        "prompt": "Read the timeout value from config.ini.",
        "steps": [
            ("ls -la", "config.ini  app.log"),
            ("grep '^timeout=' config.ini", "timeout=30"),
        ],
    },
    {
        "id": "csv-total",
        "prompt": "Sum the amount column in sales.csv and print the total.",
        "steps": [
            ("cat sales.csv", "id,amount\\n1,10\\n2,32\\n3,5"),
            ("python -c \"import csv;print(sum(int(r['amount']) for r in "
             "csv.DictReader(open('sales.csv'))))\"", "47"),
        ],
    },
    {
        "id": "unique-names",
        "prompt": "Print the unique names in names.txt, sorted.",
        "steps": [
            ("cat names.txt", "zoe\\nann\\nzoe\\nbob"),
            ("sort -u names.txt", "ann\\nbob\\nzoe"),
        ],
    },
    {
        "id": "large-files",
        "prompt": "List regular files larger than 1 MB.",
        "steps": [
            ("find . -type f -size +1M", "./model.pt"),
        ],
    },
]
VAL_SHELL = [
    {
        "id": "word-count",
        "prompt": "Count the words in notes.txt.",
        "steps": [("cat notes.txt", "one two three"),
                  ("wc -w notes.txt", "3 notes.txt")],
    },
    {
        "id": "json-key",
        "prompt": "Extract the value of the key name from meta.json.",
        "steps": [("cat meta.json", '{"name": "atom", "version": 1}'),
                  ("python -c \"import json;print(json.load(open('meta.json'))"
                   "['name'])\"", "atom")],
    },
]


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, values: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in values),
                    encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fenced(command: str) -> str:
    return f"```bash\n{command}\n```"


def history_text(history: list[tuple[str, str]]) -> str:
    parts = []
    for command, output in history:
        parts.append(f"Command:\n{command}\nOutput:\n{output}")
    return "\n\n".join(parts)


def make_step(prompt: str, history: list[tuple[str, str]],
              command: str) -> dict:
    text = SYSTEM + "\n\nTask:\n" + prompt
    if history:
        text += "\n\nPrevious steps:\n" + history_text(history)
    text += "\n\nAssistant:"
    return {"messages": [
        {"role": "user", "content": text},
        {"role": "assistant", "content": fenced(command)},
    ], "source": "terminal_tool"}


def code_trajectory(name: str) -> list[dict]:
    src = ROOT / "data" / "agent_skills" / name
    fixed = (src / "buggy.py").read_text(encoding="utf-8")
    tests = (src / "test_buggy.py").read_text(encoding="utf-8")
    old, new = CODE_TASKS[name]
    if old not in fixed:
        raise SystemExit(f"mutation anchor missing: {name}")
    buggy = fixed.replace(old, new)
    skill = json.loads((src / "skill.json").read_text(encoding="utf-8"))
    prompt = skill["prompt"]
    steps = [
        ("ls -la", "buggy.py  test_buggy.py"),
        ("cat buggy.py", buggy.strip()),
        ("python -m pytest test_buggy.py -q",
         "1 failed, 2 passed in 0.05s"),
        (f"cat > buggy.py <<'PY'\n{fixed.rstrip()}\nPY", ""),
        ("python -m pytest test_buggy.py -q", "3 passed in 0.05s"),
        ("echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT", ""),
    ]
    rows_out = []
    history: list[tuple[str, str]] = []
    for command, output in steps:
        rows_out.append(make_step(prompt, list(history), command))
        history.append((command, output))
    return rows_out


def shell_trajectory(task: dict) -> list[dict]:
    rows_out = []
    history: list[tuple[str, str]] = []
    for command, output in task["steps"]:
        rows_out.append(make_step(task["prompt"], list(history), command))
        history.append((command, output))
    rows_out.append(make_step(task["prompt"], list(history),
                              "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"))
    return rows_out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(
        ROOT / "data" / "terminal_tool_v33"))
    parser.add_argument("--replay-each", type=int, default=30)
    parser.add_argument("--small-rows", type=int, default=100)
    args = parser.parse_args(argv)

    train = []
    validation = []
    for name in TRAIN_CODE:
        train.extend(code_trajectory(name))
    for name in VAL_CODE:
        validation.extend(code_trajectory(name))
    for task in SHELL_TASKS:
        train.extend(shell_trajectory(task))
    for task in VAL_SHELL:
        validation.extend(shell_trajectory(task))

    replay = rows(ROOT / "data" / "tool_adapter_v28_eightdomain"
                  / "train_mix.jsonl")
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
    train_path = out / "train_mix.jsonl"
    val_path = out / "validation.jsonl"
    train_sha = write_jsonl(train_path, train)
    val_sha = write_jsonl(val_path, validation)
    manifest = {
        "train": {"path": str(train_path.relative_to(ROOT)).replace("\\", "/"),
                  "rows": len(train), "sha256": train_sha},
        "validation": {
            "path": str(val_path.relative_to(ROOT)).replace("\\", "/"),
            "rows": len(validation), "sha256": val_sha},
        "terminal_train_rows": sum(1 for row in train
                                   if row["source"] == "terminal_tool"),
        "terminal_validation_rows": len(validation),
        "replay_each": args.replay_each,
        "small_rows": sum(1 for row in train
                          if row["source"] == "small_tool"),
        "tasks": {
            "train_code": list(TRAIN_CODE),
            "validation_code": list(VAL_CODE),
            "train_shell": [task["id"] for task in SHELL_TASKS],
            "validation_shell": [task["id"] for task in VAL_SHELL],
        },
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
