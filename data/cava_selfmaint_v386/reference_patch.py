"""Reference patch 3: require canonical lowercase hex gate_id in verify_archive."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/evaluation.py"
OLD = '''        if (not isinstance(entry.get("gate_id"), str)
                or len(entry["gate_id"]) != 16):
            errors.append(f"{where}: invalid gate_id")
'''
NEW = '''        gate_id = entry.get("gate_id")
        if (not isinstance(gate_id, str)
                or len(gate_id) != 16
                or any(char not in "0123456789abcdef" for char in gate_id)):
            errors.append(f"{where}: invalid gate_id")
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
