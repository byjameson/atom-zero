"""Reference patch 1: _json_repairs skips deep JSON decode/encode recursion."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/instruction_repair.py"
OLD = """        for match in re.finditer(r"\\{", text):
            try:
                obj, _end = decoder.raw_decode(text[match.start():])
            except (ValueError, TypeError):
                continue
            if not isinstance(obj, dict):
                continue
            present = {str(key).lower() for key in obj}
            if all(key in present for key in wanted):
                repaired.append(json.dumps(obj, ensure_ascii=False))
"""
NEW = """        for match in re.finditer(r"\\{", text):
            try:
                obj, _end = decoder.raw_decode(text[match.start():])
                if not isinstance(obj, dict):
                    continue
                present = {str(key).lower() for key in obj}
                if all(key in present for key in wanted):
                    repaired.append(json.dumps(obj, ensure_ascii=False))
            except RecursionError:
                break
            except (ValueError, TypeError):
                continue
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
