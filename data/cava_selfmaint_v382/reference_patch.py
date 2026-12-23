"""Reference patch 3: drop None content in normalize_messages pair/list branch."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/hf_backend.py"
OLD = '''        elif isinstance(item, (tuple, list)) and len(item) == 2:
            content = str(item[1]).strip()
            if content:
                out.append({"role": str(item[0]), "content": content})
'''
NEW = '''        elif isinstance(item, (tuple, list)) and len(item) == 2:
            raw = item[1]
            content = ("" if raw is None else str(raw)).strip()
            if content:
                out.append({"role": str(item[0]), "content": content})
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
