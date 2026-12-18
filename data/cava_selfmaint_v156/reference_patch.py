"""Reference fix for an inconsistent AISC summary being accepted."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if counted > total:
        raise ValueError("AISC counts cannot exceed the spec total")
"""

NEW = """    if counted != total:
        raise ValueError("AISC counts must add up to the spec total")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/scoreboard.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: aisc counted check")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: aisc counted check")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("scoreboard_aisc_summary_total reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
