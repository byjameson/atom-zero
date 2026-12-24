"""Reference patch 4: _matches folds Turkish dotted I via turkish_lower."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/weekly_reports.py"
OLD = """        if not needle:
            return True
        fields = ("id", "title", "name", "path", "generated", "exported_at",
                  "tag")
        haystack = " ".join(
            str(entry.get(field, "") or "") for field in fields).lower()
        return needle in haystack
"""
NEW = """        if not needle:
            return True
        from atomzero.morphology import turkish_lower
        fields = ("id", "title", "name", "path", "generated", "exported_at",
                  "tag")
        haystack = turkish_lower(" ".join(
            str(entry.get(field, "") or "") for field in fields))
        return turkish_lower(needle) in haystack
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
