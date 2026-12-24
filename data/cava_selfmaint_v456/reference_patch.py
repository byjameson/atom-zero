"""Reference patch 1: source_evidence wraps non-finite limit/page OverflowError."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/doc_memory.py"
OLD = """        try:
            limit = int(limit)
        except (TypeError, ValueError) as exc:
            raise ValueError("limit must be an integer") from exc
        limit = max(1, min(limit, 50))
        clauses = ["d.source = ?"]
        params: list = [source]
        if page is not None:
            try:
                page = int(page)
            except (TypeError, ValueError) as exc:
                raise ValueError("page must be an integer") from exc
"""
NEW = """        try:
            limit = int(limit)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("limit must be an integer") from exc
        limit = max(1, min(limit, 50))
        clauses = ["d.source = ?"]
        params: list = [source]
        if page is not None:
            try:
                page = int(page)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("page must be an integer") from exc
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
