"""Reference fix for the v13 naive-now score_task issue."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "priority.py"
    text = path.read_text(encoding="utf-8")
    old = '''def score_task(record: dict, *, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
'''
    new = '''def score_task(record: dict, *, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
'''
    text = _replace(text, old, new, "score_task now")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v13 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
