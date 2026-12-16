"""Reference fix for memory_ledger.verify on a non-object JSON line."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """                missing = REQUIRED_KEYS - set(event)
"""

NEW = """                if not isinstance(event, dict):
                    errors.append(f"line {line_no}: must be a JSON object")
                    continue
                missing = REQUIRED_KEYS - set(event)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_ledger.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: verify required keys")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: verify required keys")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("memory_ledger_verify_non_object_line reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
