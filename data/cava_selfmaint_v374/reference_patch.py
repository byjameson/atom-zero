"""Reference patch 3: handle OverflowError for non-finite limits in run_approved."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/research_queue.py"
OLD = '''        try:
            limit = max(1, min(int(limit), 5))
        except (TypeError, ValueError) as exc:
            raise ResearchQueueError("limit must be an integer") from exc
'''
NEW = '''        try:
            limit = max(1, min(int(limit), 5))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ResearchQueueError("limit must be an integer") from exc
'''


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
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
