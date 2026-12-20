"""Reference fix: validate ledger entries before applying read filters.

Target: src/atomzero/memory_ledger.py:MemoryLedger.read
Selector: src/atomzero/memory_ledger.py:MemoryLedger.read:lines:104:110
(1-based inclusive lines on HEAD c2651eec / b0c40fc7 for this file)
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_STATEMENTS = '''            if op and event.get("op") != op:
                continue
            if scope and event.get("scope") != scope:
                continue
            if not isinstance(event, dict):
                raise MemoryLedgerError(
                    f"{self.path}:{line_no}: ledger entry must be a JSON object")
'''

NEW_STATEMENTS = '''            if not isinstance(event, dict):
                raise MemoryLedgerError(
                    f"{self.path}:{line_no}: ledger entry must be a JSON object")
            if op and event.get("op") != op:
                continue
            if scope and event.get("scope") != scope:
                continue
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_ledger.py"
    text = path.read_text(encoding="utf-8")
    if OLD_STATEMENTS not in text:
        raise SystemExit("anchor not found: MemoryLedger.read filters")
    if text.count(OLD_STATEMENTS) != 1:
        raise SystemExit("anchor not unique: MemoryLedger.read filters")
    path.write_text(text.replace(OLD_STATEMENTS, NEW_STATEMENTS, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("memory_ledger read validation-order reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
