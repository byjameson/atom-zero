"""Reference fix for ChatHuman.import_memory non-object entry validation.

Target: src/atomzero/chat_human.py:ChatHuman.import_memory
(lines 259:267 at HEAD 4888db3d; bug lines 266:267).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            if len(rows) > limit:
                raise ValueError(f"{key} is too large")
            clean[key] = [copy.deepcopy(row) for row in rows
                          if isinstance(row, dict)]
'''

NEW_BLOCK = '''            if len(rows) > limit:
                raise ValueError(f"{key} is too large")
            if any(not isinstance(row, dict) for row in rows):
                raise ValueError(f"{key} entries must be objects")
            clean[key] = [copy.deepcopy(row) for row in rows]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/chat_human.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: chat_human import memory rows")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: chat_human import memory rows")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("chat_human import_memory entry validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
