"""Build the v37 manifest over frozen tasks, transcripts and validation."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V37 = ROOT / "data" / "terminal_tool_v37"
BENCH_MARKERS = ("terminal-bench", "terminal_bench", "tbench")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def bundle_sha(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: rel(item)):
        digest.update(rel(path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def norm(text: str) -> str:
    return " ".join((text or "").split())


def first_user_text(row: dict) -> str:
    for message in row.get("messages", []):
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def prior_task_names() -> set[str]:
    names: set[str] = set()
    for version in ("v33", "v34", "v35", "v36"):
        path = ROOT / "data" / f"terminal_tool_{version}" / "manifest.json"
        if not path.is_file():
            continue
        tasks = json.loads(path.read_text(encoding="utf-8")).get("tasks", {})
        for values in tasks.values():
            names.update(values)
    return names


def prior_validation_prompts() -> set[str]:
    prompts: set[str] = set()
    for version in ("v33", "v34", "v35", "v36"):
        path = ROOT / "data" / f"terminal_tool_{version}" / "validation.jsonl"
        if not path.is_file():
            continue
        for row in read_jsonl(path):
            prompts.add(norm(first_user_text(row)))
    return {prompt for prompt in prompts if prompt}


def task_files(root: Path) -> dict[str, str]:
    return {rel(path): sha256_file(path)
            for path in sorted(root.rglob("*")) if path.is_file()}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",
                        default=str(V37 / "manifest.json"))
    args = parser.parse_args(argv)

    transcripts_path = V37 / "transcripts.jsonl"
    rows = read_jsonl(transcripts_path)
    if not rows:
        raise SystemExit("transcripts.jsonl is empty")

    required_row = {"task", "steps", "tests_passed", "status",
                    "marker_seen", "turns_used"}
    required_step = {"task", "turn", "history", "model_text",
                     "parsed_command", "exit_code", "output"}
    problems = []
    for row in rows:
        missing = required_row - set(row)
        if missing:
            problems.append(f"{row.get('task')}: missing {sorted(missing)}")
        for step in row.get("steps", []):
            missing = required_step - set(step)
            if missing:
                problems.append(
                    f"{row.get('task')} turn {step.get('turn')}: "
                    f"missing {sorted(missing)}")
            if step.get("parsed_command") is None:
                continue
            if step.get("exit_code") is None:
                problems.append(
                    f"{row.get('task')} turn {step.get('turn')}: "
                    "executed command without exit code")
    if problems:
        raise SystemExit("\n".join(problems))

    task_root = V37 / "tasks"
    task_names = sorted(path.name for path in task_root.iterdir()
                        if path.is_dir())
    validation_root = V37 / "validation_tasks"
    validation_rows = read_jsonl(validation_root / "validation.jsonl")
    validation_names = [row["task"] for row in validation_rows]

    prior_names = prior_task_names()
    prior_prompts = prior_validation_prompts()
    overlaps = sorted((set(task_names) | set(validation_names)) & prior_names)
    prompt_overlaps = sorted(
        row["prompt"] for row in validation_rows
        if any(norm(row["prompt"]) in prompt for prompt in prior_prompts))

    serialized = json.dumps(rows, ensure_ascii=False).lower()
    bench_hits = [marker for marker in BENCH_MARKERS
                  if marker in serialized]
    if bench_hits:
        raise SystemExit(f"held-out benchmark marker in transcripts: {bench_hits}")

    status_counts: dict[str, int] = {}
    for row in rows:
        status = row["status"]
        status_counts[status] = status_counts.get(status, 0) + 1

    task_summaries = []
    for row in rows:
        task_summaries.append({
            "task": row["task"],
            "turns_used": row["turns_used"],
            "status": row["status"],
            "tests_passed": bool(row["tests_passed"]),
            "marker_seen": bool(row["marker_seen"]),
            "parse_error": row.get("parse_error"),
            "initial_tests_passed": bool(row.get("initial_tests_passed")),
            "executed_steps": sum(
                1 for step in row["steps"]
                if step.get("parsed_command") is not None),
            "parse_error_steps": sum(
                1 for step in row["steps"]
                if step.get("parsed_command") is None),
        })

    validation_files = task_files(validation_root)
    validation_files.pop(rel(validation_root / "manifest.json"), None)
    task_hashes = task_files(task_root)
    attempt_hashes = {}
    attempts_root = V37 / "attempts"
    if attempts_root.is_dir():
        for path in sorted(attempts_root.rglob("*.jsonl")):
            attempt_hashes[rel(path)] = sha256_file(path)

    verification = None
    verification_path = V37 / "verification.json"
    if verification_path.is_file():
        verification = {
            "path": rel(verification_path),
            "sha256": sha256_file(verification_path),
            "all_ok": bool(json.loads(
                verification_path.read_text(encoding="utf-8")).get("all_ok")),
        }

    manifest = {
        "version": "v37",
        "created_at": __import__("time").strftime(
            "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "teacher": {
            "model": "Qwen/Qwen2.5-1.5B-Instruct",
            "source": "local HF cache",
            "quantization": ("4-bit nf4 (bnb_4bit_use_double_quant=True, "
                             "compute dtype float16)"),
            "decoding": "greedy (do_sample=False)",
            "max_new_tokens": 192,
            "prompt_style": "embedded",
            "system_contract": "one fenced bash command per turn",
            "max_turns": 8,
            "command_timeout_seconds": 30,
        },
        "transcripts": {
            "path": rel(transcripts_path),
            "rows": len(rows),
            "sha256": sha256_file(transcripts_path),
            "kept": len(rows),
            "passed": sum(1 for row in rows if row["tests_passed"]),
            "failed": sum(1 for row in rows if not row["tests_passed"]),
            "marker_seen": sum(1 for row in rows if row["marker_seen"]),
            "parse_errors": sum(1 for row in rows if row.get("parse_error")),
            "format_violations": sum(
                1 for row in rows for step in row["steps"]
                if step.get("format_violation")),
            "turns_total": sum(len(row["steps"]) for row in rows),
            "executed_steps": sum(
                1 for row in rows for step in row["steps"]
                if step.get("parsed_command") is not None),
            "parse_error_steps": sum(
                1 for row in rows for step in row["steps"]
                if step.get("parsed_command") is None),
            "status_counts": dict(sorted(status_counts.items())),
            "tasks": task_summaries,
        },
        "attempts": {
            "path": "data/terminal_tool_v37/attempts",
            "transcript_sha256": attempt_hashes,
        },
        "verification": verification,
        "tasks": {
            "path": rel(task_root),
            "count": len(task_names),
            "names": task_names,
            "bundle_sha256": bundle_sha(
                [path for path in task_root.rglob("*") if path.is_file()]),
            "files": task_hashes,
        },
        "validation": {
            "path": rel(validation_root),
            "rows": len(validation_rows),
            "names": validation_names,
            "jsonl": rel(validation_root / "validation.jsonl"),
            "jsonl_sha256": sha256_file(validation_root / "validation.jsonl"),
            "bundle_sha256": bundle_sha(
                [path for path in validation_root.rglob("*")
                 if path.is_file()]),
            "files": validation_files,
            "seed_rows": validation_rows,
        },
        "freshness": {
            "prior_task_names": sorted(prior_names),
            "task_name_overlap": overlaps,
            "validation_prompt_overlap": prompt_overlaps,
        },
        "held_out_benchmark_markers_in_transcripts": bench_hits,
        "training": {
            "status": "not_started",
            "adapter": None,
            "reason": ("preregistration requires at least one successful "
                       "teacher trajectory before full-tool-call adapter "
                       "training; observed passed=0"),
        },
        "notes": [
            "All transcript rows are kept, including failures.",
            "pytest after each turn is a hidden evaluation check and is not "
            "shown to the teacher.",
            "No held-out benchmark task text, cache or command was used.",
        ],
    }
    out = Path(args.out)
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "manifest": rel(out),
        "transcripts": manifest["transcripts"]["rows"],
        "passed": manifest["transcripts"]["passed"],
        "failed": manifest["transcripts"]["failed"],
        "transcripts_sha256": manifest["transcripts"]["sha256"],
        "tasks_bundle_sha256": manifest["tasks"]["bundle_sha256"],
        "validation_bundle_sha256": manifest["validation"]["bundle_sha256"],
        "validation_jsonl_sha256": manifest["validation"]["jsonl_sha256"],
        "overlaps": overlaps,
        "prompt_overlaps": prompt_overlaps,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
