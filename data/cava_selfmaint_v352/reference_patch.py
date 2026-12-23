"""Reference patch 1: identity_router.route_identity capability phrasing."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/identity_router.py"
OLD = '''    if _CAPABILITY.search(last):
        return {"handled": True, "kind": "capability",
                "answer": CAPABILITY_ANSWER}
'''
NEW = '''    if _CAPABILITY.search(last) or re.search(
            r"\\bwhat can you help me with\\b", last, re.IGNORECASE):
        return {"handled": True, "kind": "capability",
                "answer": CAPABILITY_ANSWER}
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
