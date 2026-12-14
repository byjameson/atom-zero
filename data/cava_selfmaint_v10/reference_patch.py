"""Reference fix for the v10 active-by-key tie-order task."""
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
    text = _replace(
        text,
        '" AND valid_to IS NULL ORDER BY valid_from DESC LIMIT 1",',
        '" AND valid_to IS NULL ORDER BY valid_from DESC, rowid DESC LIMIT 1",',
        "active_by_key order")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v10 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
