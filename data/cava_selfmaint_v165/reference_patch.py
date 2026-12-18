"""Reference fix for a fractional sample count being reported as known."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return int(value) if value.is_integer() else value
"""

NEW = """    return int(value) if value.is_integer() else None
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/drift.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: count return")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: count return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("drift_fractional_count_unknown reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
