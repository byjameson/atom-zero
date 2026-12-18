"""Reference fix for the plan-run limit counting invalid entries."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return [dict(run) for run in runs[-limit:] if isinstance(run, dict)]
"""

NEW = """    valid = [run for run in runs if isinstance(run, dict)]
    return [dict(run) for run in valid[-limit:]]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/plan_audit.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: plan run slice")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: plan run slice")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("plan_audit_limit_before_filter reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
