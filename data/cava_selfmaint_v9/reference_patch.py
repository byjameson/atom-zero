"""Reference fixes for the two real v9 tasks."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")

    # T1: search fallback
    text = _replace(
        text,
        "SELECT * FROM records WHERE session_id=? ORDER BY valid_from DESC",
        "SELECT * FROM records WHERE session_id=? "
        "ORDER BY valid_from DESC, rowid DESC",
        "search fallback")

    # T2: cluster list
    text = _replace(
        text,
        '" ORDER BY valid_from DESC", (session_id,)).fetchall()]',
        '" ORDER BY valid_from DESC, rowid DESC", (session_id,)).fetchall()]',
        "clusters")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v9 reference fixes applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
