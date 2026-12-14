"""v44: 1.5B self-distillation mix from the 3B+hint policy's v42 successes.

The 3B student (v41 adapter + heredoc hint) solved 11/12 fresh multi-line v42
tasks. Every executed step of those 11 trajectories becomes one SFT row. To keep
the inspection/format behavior, the 32 terminal + 22 setup rows of the frozen
v39 mix are included unchanged, plus the same 160 replay and 80 small rows.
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

V44 = ROOT / "data" / "terminal_tool_v44"
TRANSCRIPTS = V44 / "collect_3b_hint_v42" / "transcripts.jsonl"
V39_MIX = ROOT / "data" / "terminal_tool_v39" / "train_mix.jsonl"
REPLAY_PATH = ROOT / "data" / "tool_adapter_v28_eightdomain" / "train_mix.jsonl"

FENCE = "```bash\n{command}\n```"
REPLAY_SOURCES = ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                  "fibonacci_tool", "factorial_tool", "prime_tool",
                  "modpow_tool")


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


def verify(row: dict, label: str) -> None:
    serialized = json.dumps(row).lower()
    if "terminal-bench" in serialized or "terminal_bench" in serialized:
        raise SystemExit(f"{label}: forbidden benchmark string")
    assistant = row["messages"][1]["content"]
    if assistant.count("```") != 2:
        raise SystemExit(f"{label}: not exactly one fence")
    command = assistant.split("```")[1]
    command = command.split("\n", 1)[1] if "\n" in command else ""
    if not command.strip():
        raise SystemExit(f"{label}: empty command")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(V44))
    parser.add_argument("--replay-each", type=int, default=20)
    parser.add_argument("--small-rows", type=int, default=80)
    args = parser.parse_args(argv)
    out = Path(args.out_dir)

    transcripts = read_rows(TRANSCRIPTS)
    passed = [row for row in transcripts if row.get("tests_passed")]
    failed = [row for row in transcripts if not row.get("tests_passed")]
    if len(transcripts) != 12 or len(passed) != 11 or len(failed) != 1:
        raise SystemExit("expected 12 transcripts, 11 passed and 1 failed")

    v39_rows = read_rows(V39_MIX)
    v39_kept = [row for row in v39_rows
                if row.get("source") in ("terminal_tool", "teacher_setup")]
    if len(v39_kept) != 54:
        raise SystemExit(f"expected 54 v39 terminal/setup rows, "
                         f"got {len(v39_kept)}")

    train: list[dict] = [dict(row) for row in v39_kept]
    distill_tasks: dict[str, int] = {}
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
                "source": "self_distill_3b",
            }
            verify(item, f"{row['task']} turn {step['turn']}")
            train.append(item)
            count += 1
        distill_tasks[row["task"]] = count
    distill_rows = sum(distill_tasks.values())
    if distill_rows != 46:
        raise SystemExit(f"expected 46 self-distill rows, got {distill_rows}")

    replay = read_rows(REPLAY_PATH)
    replay_rows = 0
    for source in REPLAY_SOURCES:
        selected = [row for row in replay if row.get("source") == source]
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
    small_rows = args.small_rows

    rows_total = len(train)
    if rows_total != len(v39_kept) + distill_rows + replay_rows + small_rows:
        raise SystemExit("train row count mismatch")
    train_path = out / "train_mix.jsonl"
    train_sha = write_jsonl(train_path, train)

    manifest = {
        "version": "v44-self-distill",
        "created_at": __import__("time").strftime(
            "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "transcripts": {
            "path": rel(TRANSCRIPTS),
            "rows": len(transcripts),
            "passed": len(passed),
            "failed": len(failed),
            "sha256": sha256(TRANSCRIPTS),
            "passed_tasks": sorted(row["task"] for row in passed),
        },
        "train": {
            "path": rel(train_path),
            "rows": rows_total,
            "sha256": train_sha,
            "v39_terminal_setup_rows": len(v39_kept),
            "self_distill_rows": distill_rows,
            "self_distill_by_task": distill_tasks,
            "replay_rows": replay_rows,
            "small_rows": small_rows,
        },
        "recipe": {
            "base": "byjameson/atom-zero-1.5b",
            "init_adapter": "tmp/terminal_tool_adapter_v39/adapter",
            "kl_ref": "tmp/terminal_tool_adapter_v39/adapter",
            "steps": 300,
            "seq": 512,
            "batch": 4,
            "grad_accum": 2,
            "lr": 2e-5,
            "warmup": 20,
            "rank": 32,
            "alpha": 64,
            "kl_beta": 0.2,
            "kl_temp": 2.0,
            "seed": 75,
            "load_4bit": True,
            "hardware": "free Colab T4",
        },
    }
    manifest_path = out / "train_mix_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
    print(json.dumps({
        "train_rows": rows_total,
        "train_sha256": train_sha,
        "v39_rows": len(v39_kept),
        "self_distill_rows": distill_rows,
        "replay_rows": replay_rows,
        "small_rows": small_rows,
        "manifest": rel(manifest_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
