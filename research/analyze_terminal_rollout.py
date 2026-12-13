"""Summarize a terminal rollout transcript: actions, repetition, failures."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def action_kind(command: str) -> str:
    text = (command or "").strip()
    if text.startswith("cat >") or "<<'PY'" in text:
        return "heredoc_edit"
    if text.startswith("sed -i") or text.startswith("python - <<"):
        return "inline_edit"
    if "pytest" in text:
        return "pytest"
    if text.startswith("cat "):
        return "inspect"
    if text.startswith("ls"):
        return "list"
    if text.startswith("echo COMPLETE"):
        return "marker"
    return "other"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcripts", required=True)
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    rows = read_rows(Path(args.transcripts))

    summary = []
    for row in rows:
        kinds = Counter()
        commands = []
        for step in row.get("steps", []):
            command = step.get("parsed_command")
            if command is None:
                kinds["parse_error"] += 1
                continue
            commands.append(" ".join(command.split()))
            kinds[action_kind(command)] += 1
        repeats = {cmd: n for cmd, n in Counter(commands).items() if n > 1}
        summary.append({
            "task": row["task"],
            "status": row["status"],
            "tests_passed": bool(row["tests_passed"]),
            "marker_seen": bool(row["marker_seen"]),
            "turns": row["turns_used"],
            "action_counts": dict(sorted(kinds.items())),
            "used_heredoc": kinds["heredoc_edit"] > 0,
            "repeated_commands": repeats,
            "final_verify_tail": (row.get("final_verify_output") or "")
            .strip().splitlines()[-1] if row.get("final_verify_output")
            else "",
        })

    payload = {
        "transcripts": str(args.transcripts),
        "tasks": len(rows),
        "passed": sum(1 for row in summary if row["tests_passed"]),
        "status_counts": dict(sorted(Counter(
            row["status"] for row in summary).items())),
        "heredoc_tasks": [row["task"] for row in summary
                          if row["used_heredoc"]],
        "rows": summary,
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
