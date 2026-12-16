"""Reference fix for memory_ledger.read on a non-object JSON line."""
from __future__ import annotations

import argparse
from pathlib import Path

# The append line also occurs in ``verify`` with a deeper indent, so the
# replacement is scoped to the ``read`` method source.
OLD = """            entries.append(event)
"""

NEW = """            if not isinstance(event, dict):
                raise MemoryLedgerError(
                    f"{self.path}:{line_no}: ledger entry must be a JSON object")
            entries.append(event)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_ledger.py"
    text = path.read_text(encoding="utf-8")
    start = text.index("    def read(")
    end = text.index("    def verify(")
    method = text[start:end]
    if OLD not in method:
        raise SystemExit("anchor not found: read append")
    if method.count(OLD) != 1:
        raise SystemExit("anchor not unique: read append")
    path.write_text(
        text[:start] + method.replace(OLD, NEW, 1) + text[end:],
        encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("memory_ledger_read_non_object_line reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
