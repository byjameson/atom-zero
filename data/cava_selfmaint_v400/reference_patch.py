"""Reference patch 1: normalize invalid chunks in research_queue._page_row."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/research_queue.py"
OLD = """def _page_row(page) -> dict:
    page = page if isinstance(page, dict) else {}
    try:
        chunks = int(page.get("chunks", 0))
    except (TypeError, ValueError):
        chunks = 0
    return {"source": str(page.get("source", "")),
            "title": str(page.get("title", "")),
            "chunks": chunks,
            "preview": str(page.get("preview", ""))[:200]}
"""
NEW = """def _page_row(page) -> dict:
    page = page if isinstance(page, dict) else {}
    raw = page.get("chunks", 0)
    if isinstance(raw, bool):
        chunks = 0
    else:
        try:
            chunks = max(0, int(raw))
        except (TypeError, ValueError, OverflowError):
            chunks = 0
    return {"source": str(page.get("source", "")),
            "title": str(page.get("title", "")),
            "chunks": chunks,
            "preview": str(page.get("preview", ""))[:200]}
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
