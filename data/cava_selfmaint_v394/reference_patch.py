"""Reference patch 3: deduplicate and sort relations with Turkish-aware _fold."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/relations.py"
OLD = '''    deduped = {}
    for item in found:
        key = (item["relation"], item["subject"].casefold(),
               item["object"].casefold(), item["source"], item["page"],
               item["section"])
        deduped.setdefault(key, item)
    ordered = sorted(
        deduped.values(),
        key=lambda item: (item["relation"], item["subject"].casefold(),
                          item["object"].casefold(), item["source"],
                          item["page"] or 0, item["section"]))
'''
NEW = '''    deduped = {}
    for item in found:
        key = (item["relation"], _fold(item["subject"]),
               _fold(item["object"]), item["source"], item["page"],
               item["section"])
        deduped.setdefault(key, item)
    ordered = sorted(
        deduped.values(),
        key=lambda item: (item["relation"], _fold(item["subject"]),
                          _fold(item["object"]), item["source"],
                          item["page"] or 0, item["section"]))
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
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
