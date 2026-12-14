"""v47: append the 3B policy's v45 successes to the v44 distillation mix."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V44 = ROOT / "data" / "terminal_tool_v44" / "train_mix.jsonl"
V45_TRANSCRIPTS = (ROOT / "data" / "terminal_tool_v41" / "rollout_v45_3b"
                   / "transcripts.jsonl")
OUT_DIR = ROOT / "data" / "terminal_tool_v47"
FENCE = "```bash\n{command}\n```"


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
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args(argv)
    out = Path(args.out_dir)

    base = read_rows(V44)
    if len(base) != 340:
        raise SystemExit(f"expected 340 v44 rows, got {len(base)}")

    transcripts = read_rows(V45_TRANSCRIPTS)
    passed = [row for row in transcripts if row.get("tests_passed")]
    if len(transcripts) != 12 or len(passed) != 6:
        raise SystemExit("expected 12 v45 transcripts and 6 passes")

    train = [dict(row) for row in base]
    by_task: dict[str, int] = {}
    for row in passed:
        count = 0
        for step in row["steps"]:
            command = step.get("parsed_command")
            if command is None or step.get("format_violation"):
                continue
            item = {"messages": [
                {"role": "user", "content": step["prompt"]},
                {"role": "assistant", "content": FENCE.format(command=command)},
            ], "source": "self_distill_3b_v45"}
            verify(item, f"{row['task']} turn {step['turn']}")
            train.append(item)
            count += 1
        by_task[row["task"]] = count
    appended = sum(by_task.values())
    if appended != 28:
        raise SystemExit(f"expected 28 new rows, got {appended}")

    path = out / "train_mix.jsonl"
    sha = write_jsonl(path, train)
    manifest = {
        "version": "v47-distill-v45",
        "created_at": __import__("time").strftime(
            "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "base_mix": rel(V44),
        "base_rows": len(base),
        "v45_transcripts": rel(V45_TRANSCRIPTS),
        "v45_transcripts_sha256": sha256(V45_TRANSCRIPTS),
        "v45_passed_tasks": sorted(row["task"] for row in passed),
        "appended_rows": appended,
        "appended_by_task": by_task,
        "rows": len(train),
        "sha256": sha,
        "recipe": {
            "base": "byjameson/atom-zero-1.5b",
            "init_adapter": "tmp/hf_v44b/v44_1p5b/adapter",
            "kl_ref": "tmp/hf_v44b/v44_1p5b/adapter",
            "steps": 300, "seq": 512, "batch": 1, "grad_accum": 8,
            "lr": 2e-5, "warmup": 20, "rank": 32, "alpha": 64,
            "kl_beta": 0.2, "kl_temp": 2.0, "seed": 76,
            "load_4bit": True, "hardware": "free Colab T4",
        },
    }
    manifest_path = out / "train_mix_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
    print(json.dumps({"rows": len(train), "sha256": sha,
                      "appended": appended, "by_task": by_task,
                      "manifest": rel(manifest_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
