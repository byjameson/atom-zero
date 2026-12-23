"""Reference patch 2: claims.link_evidence non-string chunk validation."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/claims.py"
OLD = '''        for hit in hit_list:
            chunk = str(hit.get("chunk", "")).strip()
            if not chunk:
                continue
'''
NEW = '''        for hit in hit_list:
            raw_chunk = hit.get("chunk")
            if not isinstance(raw_chunk, str):
                continue
            chunk = raw_chunk.strip()
            if not chunk:
                continue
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
