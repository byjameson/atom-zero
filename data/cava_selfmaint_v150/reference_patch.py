"""Reference fix for creating records directly in a terminal state."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        if state not in ALLOWED[type]:
            raise ValueError(f"invalid {type} state: {state}")
"""

NEW = """        if state not in ALLOWED[type]:
            raise ValueError(f"invalid {type} state: {state}")
        if not ALLOWED[type][state]:
            raise ValueError(
                f"cannot create a record in terminal state: {state}")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: add_record state check")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: add_record state check")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("conversation_memory_terminal_initial_state reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
