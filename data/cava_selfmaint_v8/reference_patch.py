"""Reference fixes for the two real v8 tasks."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    # T1: per-entry validity and the correct return value.
    path = repo / "src" / "atomzero" / "scoreboard.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(
        text,
        '        where = f"entry {index}"\n',
        '        where = f"entry {index}"\n        before = len(errors)\n',
        "where")
    text = _replace(
        text,
        "        if not errors:\n            valid.append(entry)\n",
        "        if len(errors) == before:\n            valid.append(entry)\n",
        "valid append")
    text = _replace(text, "    return errors, runs\n",
                    "    return errors, valid\n", "return")
    path.write_text(text, encoding="utf-8")

    # T2: deterministic newest-first ordering on same-second rows.
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(
        text,
        '        sql += " ORDER BY valid_from DESC"\n',
        '        sql += " ORDER BY valid_from DESC, rowid DESC"\n',
        "records order")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v8 reference fixes applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
