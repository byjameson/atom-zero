"""Reference fix for MemoryLedger.read non-positive limit handling.

Target: src/atomzero/memory_ledger.py:MemoryLedger.read (method),
last return line 112 at HEAD ea9c36a0 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        return entries[-max(1, int(limit)):][::-1]
'''

NEW_BLOCK = '''        limit = int(limit)
        if limit <= 0:
            return []
        return entries[-limit:][::-1]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_ledger.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: MemoryLedger.read limit")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: MemoryLedger.read limit")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("memory_ledger read non-positive limit fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
