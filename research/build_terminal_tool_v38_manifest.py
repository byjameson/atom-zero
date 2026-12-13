"""Build the frozen v38 manifest over tasks, validation, transcripts and checks."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V38 = ROOT / "data" / "terminal_tool_v38"
ATTEMPT = V38 / "attempts" / "kaggle7b_inspect"
BENCH_MARKERS = ("terminal-bench", "terminal_bench", "tbench")
PRIOR_VERSIONS = ("v33", "v34", "v35", "v36", "v37")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def bundle_sha(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=rel):
        digest.update(rel(path).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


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
            names.update(row["task"] for row in read_jsonl(validation))
    return names


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(V38 / "manifest.json"))
    parser.add_argument("--attempt", default=str(ATTEMPT))
    args = parser.parse_args(argv)
    attempt = Path(args.attempt)
    transcripts_path = attempt / "transcripts.jsonl"
    rows = read_jsonl(transcripts_path)
    if not rows:
        raise SystemExit("empty transcripts")

    task_root = V38 / "tasks"
    task_names = sorted(path.name for path in task_root.iterdir()
                        if path.is_dir())
    row_names = sorted(row["task"] for row in rows)
    if row_names != task_names:
        raise SystemExit(f"transcript tasks do not match frozen tasks: "
                         f"{row_names} vs {task_names}")

    problems = []
    for row in rows:
        for key in ("task", "steps", "tests_passed", "status",
                    "marker_seen", "turns_used"):
            if key not in row:
                problems.append(f"{row.get('task')}: missing {key}")
        for step in row.get("steps", []):
            for key in ("turn", "history", "model_text", "parsed_command",
                        "exit_code", "output"):
                if key not in step:
                    problems.append(
                        f"{row.get('task')} turn {step.get('turn')}: "
                        f"missing {key}")
            if step.get("parsed_command") is not None and \
                    step.get("exit_code") is None:
                problems.append(
                    f"{row.get('task')} turn {step.get('turn')}: command "
                    "without exit code")
    if problems:
        raise SystemExit("\n".join(problems))

    serialized = json.dumps(rows, ensure_ascii=False).lower()
    bench_hits = [marker for marker in BENCH_MARKERS if marker in serialized]
    if bench_hits:
        raise SystemExit(f"held-out marker in transcripts: {bench_hits}")

    validation_root = V38 / "validation_tasks"
    validation_rows = read_jsonl(validation_root / "validation.jsonl")
    validation_names = [row["task"] for row in validation_rows]

    prior = prior_names()
    clashes = sorted((set(task_names) | set(validation_names)) & prior)
    if clashes:
        raise SystemExit(f"task-name overlap with prior versions: {clashes}")

    status_counts: dict[str, int] = {}
    for row in rows:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1

    verification_path = V38 / "verification.json"
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    verification_files = [path for path in validation_root.rglob("*")
                          if path.is_file()]
    task_files = [path for path in task_root.rglob("*") if path.is_file()]
    attempt_hashes = {}
    if attempt.is_dir():
        for path in sorted(attempt.rglob("*.jsonl")):
            attempt_hashes[rel(path)] = sha256(path)
    run_metadata_path = attempt / "run_metadata.json"
    run_metadata = (json.loads(run_metadata_path.read_text(encoding="utf-8"))
                    if run_metadata_path.is_file() else None)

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

    first = rows[0]
    manifest = {
        "version": "v38",
        "created_at": __import__("time").strftime(
            "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
        "teacher": {
            "model": first.get("teacher", {}).get("model"),
            "quantization": first.get("teacher", {}).get("quantization"),
            "decoding": first.get("teacher", {}).get("decoding"),
            "max_new_tokens": first.get("teacher", {}).get("max_new_tokens"),
            "seed_inspect": ["cat buggy.py", "cat test_buggy.py"],
            "prompt_style": first.get("prompt_style"),
            "system_contract": "one fenced bash command per turn",
            "max_turns": 8,
            "command_timeout_seconds": 30,
            "kernel_ref": (run_metadata or {}).get("kernel_ref"),
            "kernel_status": (run_metadata or {}).get("kernel_status"),
            "gpu": (run_metadata or {}).get("hardware"),
        },
        "transcripts": {
            "path": rel(transcripts_path),
            "rows": len(rows),
            "sha256": sha256(transcripts_path),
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
            "status_counts": dict(sorted(status_counts.items())),
            "tasks": task_summaries,
            "attempts": attempt_hashes,
        },
        "tasks": {
            "path": rel(task_root),
            "count": len(task_names),
            "names": task_names,
            "bundle_sha256": bundle_sha(task_files),
            "files": {rel(path): sha256(path) for path in task_files},
        },
        "validation": {
            "path": rel(validation_root),
            "rows": len(validation_rows),
            "names": validation_names,
            "jsonl": rel(validation_root / "validation.jsonl"),
            "jsonl_sha256": sha256(validation_root / "validation.jsonl"),
            "bundle_sha256": bundle_sha(verification_files),
            "files": {rel(path): sha256(path)
                      for path in verification_files},
            "seed_rows": validation_rows,
        },
        "verification": {
            "path": rel(verification_path),
            "sha256": sha256(verification_path),
            "all_ok": bool(verification.get("all_ok")),
        },
        "freshness": {
            "prior_task_names": sorted(prior),
            "task_name_overlap": [],
            "validation_prompt_overlap": [],
        },
        "held_out_benchmark_markers_in_transcripts": bench_hits,
        "training": {
            "status": "not_started",
            "adapter": None,
            "reason": ("v38 freezes data only; adapter training is a separate "
                       "pre-registered branch"),
        },
        "run_metadata": run_metadata,
        "notes": [
            "All transcript rows are kept, including failures.",
            "pytest after each turn is hidden from the teacher.",
            "No held-out benchmark task text, cache or command is used.",
        ],
    }
    out = Path(args.out)
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "manifest": rel(out),
        "tasks": len(task_names),
        "validation": len(validation_rows),
        "transcripts": len(rows),
        "passed": manifest["transcripts"]["passed"],
        "failed": manifest["transcripts"]["failed"],
        "transcripts_sha256": manifest["transcripts"]["sha256"],
        "tasks_bundle_sha256": manifest["tasks"]["bundle_sha256"],
        "validation_bundle_sha256": manifest["validation"]["bundle_sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
