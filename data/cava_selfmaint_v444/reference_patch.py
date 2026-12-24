"""Reference patch 1: due_soon_tasks catches OverflowError for non-finite days."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/briefing.py"
OLD = """def due_soon_tasks(session_data: dict | None, days: int = 7,
                   today: str | None = None) -> list[dict]:
    try:
        days = max(1, min(int(days), 90))
    except (TypeError, ValueError):
        days = 7
    today = today or date.today().isoformat()
"""
NEW = """def due_soon_tasks(session_data: dict | None, days: int = 7,
                   today: str | None = None) -> list[dict]:
    try:
        days = max(1, min(int(days), 90))
    except (TypeError, ValueError, OverflowError):
        days = 7
    today = today or date.today().isoformat()
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / TARGET
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(f"anchor occurs {count} times in {path}, expected 1")
    out = text.replace(OLD, NEW, 1)
    if newline != "\n":
        out = out.replace("\n", newline)
    path.write_bytes(out.encode("utf-8"))
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
