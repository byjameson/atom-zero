"""Reference patch 4: skills._validate_skill strict max_chunks integer."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/skills.py"
OLD = '''    try:
        max_chunks = max(1, min(int(data.get("max_chunks", 4)), 12))
    except (TypeError, ValueError) as exc:
        raise SkillError(
            f"{path.name}: max_chunks must be an integer") from exc
'''
NEW = '''    raw_max_chunks = data.get("max_chunks", 4)
    if isinstance(raw_max_chunks, bool) or not isinstance(raw_max_chunks, int):
        raise SkillError(f"{path.name}: max_chunks must be an integer")
    max_chunks = max(1, min(raw_max_chunks, 12))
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
