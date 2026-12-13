"""v39: SFT mix from the eleven pytest-passed Colab 7B teacher trajectories.

This branch changes the learning signal, not only the count:

* 32 terminal rows from all executed steps of the 11 passed trajectories;
* 22 setup rows that replay the executed `cat buggy.py` / `cat test_buggy.py`
  inspection steps with their real outputs, teaching first-turn inspection;
* the same 160 replay + 80 small-function rows as v37/v38.

The validation split is a canonical next-command set built from the fresh v39
validation tasks: two code trajectories with seven steps each and two shell
trajectories with three steps each.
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

V39 = ROOT / "data" / "terminal_tool_v39"
ATTEMPT = V39 / "attempts" / "colab7b"
TRANSCRIPTS = ATTEMPT / "transcripts.jsonl"
FROZEN_VALIDATION = V39 / "validation_tasks" / "validation.jsonl"
VERIFICATION = V39 / "verification.json"
REPLAY_PATH = ROOT / "data" / "tool_adapter_v28_eightdomain" / "train_mix.jsonl"

FENCE = "```bash\n{command}\n```"
COMPLETE = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"
HEREDOC = "cat > buggy.py <<'PY'"
PYTEST = "/usr/bin/python3 -m pytest test_buggy.py -q"
REPLAY_SOURCES = ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                  "fibonacci_tool", "factorial_tool", "prime_tool",
                  "modpow_tool")
EXPECTED_VALIDATION = ("median_of_three", "product_of_list",
                       "git-commit-count", "newest-file")
EXPECTED_PASSED = {"abs_diff", "bool_to_int", "count_above", "double_values",
                   "first_char", "is_even", "join_words", "min_max_diff",
                   "remove_spaces", "sign_text", "swap_case"}


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in rows),
                    encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def fenced(command: str) -> str:
    return FENCE.format(command=command)


def make_step(system: str, prompt: str,
              history: list[tuple[str, str]], command: str,
              source: str = "terminal_tool") -> dict:
    text = system + "\n\nTask:\n" + prompt
    if history:
        text += "\n\nPrevious steps:\n" + "\n\n".join(
            f"Command:\n{c}\nOutput:\n{o}" for c, o in history)
    text += "\n\nAssistant:"
    return {"messages": [{"role": "user", "content": text},
                         {"role": "assistant", "content": fenced(command)}],
            "source": source}


def trajectory(system: str, prompt: str,
               steps: list[tuple[str, str]]) -> list[dict]:
    out, history = [], []
    for command, output in steps:
        out.append(make_step(system, prompt, list(history), command))
        history.append((command, output))
    return out


def code_steps(buggy: str, tests: str, fixed: str,
               fail_tail: str, pass_tail: str) -> list[tuple[str, str]]:
    passing = f"{HEREDOC}\n{fixed.rstrip()}\nPY"
    return [
        ("ls -la", "buggy.py  test_buggy.py"),
        ("cat buggy.py", buggy.strip()),
        ("cat test_buggy.py", tests.strip()),
        (PYTEST, fail_tail),
        (passing, ""),
        (PYTEST, pass_tail),
        (COMPLETE, ""),
    ]


def shell_steps(probe: str, probe_output: str,
                listing: str) -> list[tuple[str, str]]:
    return [("ls -la", listing), (probe, probe_output), (COMPLETE, "")]


def verify_terminal_row(row: dict, label: str) -> None:
    if row.get("source") not in ("terminal_tool", "teacher_setup"):
        raise SystemExit(f"{label}: unexpected source")
    serialized = json.dumps(row).lower()
    if "terminal-bench" in serialized or "terminal_bench" in serialized:
        raise SystemExit(f"{label}: forbidden benchmark string")
    assistant = row["messages"][1]["content"]
    stripped = assistant.strip()
    if not (stripped.startswith("```") and stripped.endswith("```")):
        raise SystemExit(f"{label}: assistant text outside fence")
    if assistant.count("```") != 2:
        raise SystemExit(f"{label}: assistant must contain exactly one fence")
    command = assistant.split("```")[1]
    command = command.split("\n", 1)[1] if "\n" in command else ""
    if not command.strip() or command.strip() == "bash":
        raise SystemExit(f"{label}: empty command")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(V39))
    parser.add_argument("--replay-each", type=int, default=20)
    parser.add_argument("--small-rows", type=int, default=80)
    args = parser.parse_args(argv)
    out = Path(args.out_dir)

    transcripts = read_rows(TRANSCRIPTS)
    passed = [row for row in transcripts if row.get("tests_passed")]
    failed = [row for row in transcripts if not row.get("tests_passed")]
    if len(transcripts) != 16 or len(passed) != 11 or len(failed) != 5:
        raise SystemExit("expected 16 transcripts, 11 passed and 5 failed")
    if {row["task"] for row in passed} != EXPECTED_PASSED:
        raise SystemExit("unexpected passed task set")
    systems = {row["system"] for row in passed}
    if len(systems) != 1:
        raise SystemExit("teacher SYSTEM prompt differs between rows")
    system = systems.pop()

    train: list[dict] = []
    terminal_tasks: dict[str, int] = {}
    for row in passed:
        count = 0
        for step in row["steps"]:
            command = step.get("parsed_command")
            if command is None or step.get("format_violation"):
                continue
            item = {
                "messages": [
                    {"role": "user", "content": step["prompt"]},
                    {"role": "assistant", "content": fenced(command)},
                ],
                "source": "terminal_tool",
            }
            verify_terminal_row(item, f"{row['task']} turn {step['turn']}")
            train.append(item)
            count += 1
        terminal_tasks[row["task"]] = count
    terminal_rows = len(train)
    if terminal_rows != 32:
        raise SystemExit(f"expected 32 terminal rows, got {terminal_rows}")

    setup_rows = 0
    setup_history: dict[str, list[tuple[str, str]]] = {}
    for row in passed:
        history = setup_history.setdefault(row["task"], [])
        for step in row.get("setup_steps", []):
            command = step.get("command")
            if not command:
                continue
            item = make_step(system, row["task_prompt"], list(history),
                             command, source="teacher_setup")
            verify_terminal_row(item, f"{row['task']} setup {command}")
            train.append(item)
            history.append((command, step.get("output") or ""))
            setup_rows += 1
    if setup_rows != 22:
        raise SystemExit(f"expected 22 setup rows, got {setup_rows}")

    replay = read_rows(REPLAY_PATH)
    replay_counts = {}
    for source in REPLAY_SOURCES:
        selected = [row for row in replay if row.get("source") == source]
        if len(selected) < args.replay_each:
            raise SystemExit(f"not enough replay rows: {source}")
        train.extend(dict(row) for row in selected[:args.replay_each])
        replay_counts[source] = args.replay_each
    replay_rows = sum(replay_counts.values())
    if replay_rows != args.replay_each * len(REPLAY_SOURCES):
        raise SystemExit("replay row count mismatch")

    for index in range(args.small_rows):
        signature, body = SMALL_TOOLS[index % len(SMALL_TOOLS)]
        prompt = (f"Write only a Python function {signature} that does the "
                  "obvious thing indicated by its name. Return code only.")
        train.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": f"def {signature}:\n    {body}"},
        ], "source": "small_tool"})
    small_rows = sum(1 for row in train if row["source"] == "small_tool")
    if small_rows != args.small_rows:
        raise SystemExit("small row count mismatch")

    frozen_rows = read_rows(FROZEN_VALIDATION)
    if tuple(row["task"] for row in frozen_rows) != EXPECTED_VALIDATION:
        raise SystemExit("frozen validation task order changed")
    verification = json.loads(VERIFICATION.read_text(encoding="utf-8"))
    code_checks = {item["task"]: item
                   for item in verification.get("validation_code", [])}
    if not code_checks:
        code_checks = {item["task"]: item for item in verification["code"]
                       if item["split"] == "validation"}
    shell_checks = {item["task"]: item for item in verification["shell"]}

    validation: list[dict] = []
    rows_per_task = {}
    for frozen in frozen_rows:
        task = frozen["task"]
        prompt = frozen["prompt"]
        if frozen["kind"] == "code":
            task_dir = ROOT / frozen["task_dir"]
            buggy = (task_dir / "buggy.py").read_text(encoding="utf-8")
            tests = (task_dir / "test_buggy.py").read_text(encoding="utf-8")
            fixed = (task_dir / "fixed.py").read_text(encoding="utf-8")
            check = code_checks.get(task)
            if not check:
                raise SystemExit(f"missing verification record: {task}")
            steps = code_steps(buggy, tests, fixed,
                               check["buggy"]["tail"], check["fixed"]["tail"])
        elif frozen["kind"] == "shell":
            check = shell_checks.get(task)
            if not check:
                raise SystemExit(f"missing shell probe: {task}")
            listing = (".git  events.txt" if task == "git-commit-count"
                       else "newest.txt  notes.txt")
            steps = shell_steps(check["probe"], check["result"]["output"],
                                listing)
        else:
            raise SystemExit(f"unknown validation kind: {frozen['kind']}")
        rows = trajectory(system, prompt, steps)
        for index, row in enumerate(rows):
            verify_terminal_row(row, f"validation {task} step {index + 1}")
        validation.extend(rows)
        rows_per_task[task] = len(rows)

    if len(validation) != 20:
        raise SystemExit(f"expected 20 validation rows, got {len(validation)}")
    if sum(rows_per_task.values()) != len(validation):
        raise SystemExit("validation row count mismatch")

    train_path = out / "train_mix.jsonl"
    val_path = out / "validation.jsonl"
    train_sha = write_jsonl(train_path, train)
    val_sha = write_jsonl(val_path, validation)

    rows_total = len(train)
    if rows_total != terminal_rows + setup_rows + replay_rows + small_rows:
        raise SystemExit("train row count mismatch")
    gate_total = len(validation)

    manifest = {
        "version": "v39-train",
        "created_at": __import__("time").strftime(
            "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "transcripts": {
            "path": rel(TRANSCRIPTS),
            "rows": len(transcripts),
            "passed": len(passed),
            "failed": len(failed),
            "sha256": sha256(TRANSCRIPTS),
            "summary_path": rel(ATTEMPT / "transcripts_summary.json"),
            "summary_sha256": sha256(ATTEMPT / "transcripts_summary.json"),
            "passed_tasks": sorted(row["task"] for row in passed),
            "failed_tasks": sorted(row["task"] for row in failed),
        },
        "teacher": {
            "model": json.loads((ATTEMPT / "transcripts_summary.json")
                                .read_text(encoding="utf-8"))["teacher_model"],
            "quantization": "4-bit nf4",
            "decoding": "greedy (do_sample=False)",
            "max_new_tokens": 192,
            "seed_inspect": ["cat buggy.py", "cat test_buggy.py"],
            "task_bundle_sha256": json.loads(
                (ATTEMPT / "transcripts_summary.json")
                .read_text(encoding="utf-8"))["task_bundle_sha256"],
            "gpu": "Tesla T4 (Colab)",
        },
        "train": {
            "path": rel(train_path),
            "rows": rows_total,
            "sha256": train_sha,
            "terminal_rows": terminal_rows,
            "terminal_rows_by_task": terminal_tasks,
            "setup_rows": setup_rows,
            "replay_rows": replay_rows,
            "small_rows": small_rows,
        },
        "replay": {"each": args.replay_each, "rows": replay_rows,
                   "sources": list(REPLAY_SOURCES),
                   "path": rel(REPLAY_PATH)},
        "validation": {
            "path": rel(val_path),
            "rows": gate_total,
            "sha256": val_sha,
            "frozen_source": rel(FROZEN_VALIDATION),
            "frozen_source_sha256": sha256(FROZEN_VALIDATION),
            "verification_path": rel(VERIFICATION),
            "verification_sha256": sha256(VERIFICATION),
            "rows_per_task": rows_per_task,
            "construction": ("2 code trajectories x 7 steps + 2 shell "
                             "trajectories x 3 steps"),
        },
        "gate": {
            "total": gate_total,
            "fence_min": 15,
            "exact_min": 9,
            "baseline_fence_min": 19,
            "rate_basis": {"fence": "15/20 frozen; not below best baseline",
                           "exact": "9/20 frozen; strictly above both baselines"},
            "require_strictly_better_than": ("v37 and v38 adapters on the "
                                             "same validation rows"),
        },
        "recipe": {
            "base": "byjameson/atom-zero-1.5b",
            "steps": 300,
            "seq": 512,
            "batch": 1,
            "grad_accum": 8,
            "lr": 2e-5,
            "warmup": 20,
            "rank": 32,
            "alpha": 64,
            "kl_beta": 0.2,
            "kl_temp": 2.0,
            "seed": 72,
            "init_adapter": "tmp/terminal_tool_adapter_v38/adapter",
            "kl_ref": "tmp/terminal_tool_adapter_v38/adapter",
            "load_4bit": True,
        },
    }
    manifest_path = out / "train_mix_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
    print(json.dumps({
        "train_rows": rows_total,
        "train_sha256": train_sha,
        "terminal_rows": terminal_rows,
        "terminal_rows_by_task": terminal_tasks,
        "setup_rows": setup_rows,
        "replay_rows": replay_rows,
        "small_rows": small_rows,
        "validation_rows": gate_total,
        "validation_sha256": val_sha,
        "fence_min": 15,
        "exact_min": 9,
        "manifest": rel(manifest_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
