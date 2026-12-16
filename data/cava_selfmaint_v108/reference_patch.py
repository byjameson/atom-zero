"""Reference fix for prepared plan_audit CLI input errors."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if args.file:
        raw = json.loads(open(args.file, encoding="utf-8").read())
    elif args.steps:
        raw = json.loads(args.steps)
    else:
        raw = json.loads(sys.stdin.read() or "[]")
"""

NEW = """    try:
        if args.file:
            raw = json.loads(open(args.file, encoding="utf-8").read())
        elif args.steps:
            raw = json.loads(args.steps)
        else:
            raw = json.loads(sys.stdin.read() or "[]")
    except (OSError, ValueError) as exc:
        print(f"atomzero-plan: {exc}", file=sys.stderr)
        return 2
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/plan_audit.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: main plan JSON loading block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: main plan JSON loading block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("plan_audit_cli_input_errors reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
