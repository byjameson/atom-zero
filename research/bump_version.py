"""Bump the current release pointer in the files users actually read.

Old release notes, cards for past versions and blog posts are never touched.
Only the current-pointer files listed here are rewritten.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CURRENT_FILES = (
    "pyproject.toml",
    "src/atomzero/__init__.py",
    "README.md",
    "docs/MODEL_CARD.md",
    "docs/MODEL_CARD_150M.md",
    "docs/MODEL_CARD_1.5B.md",
    "docs/NEXT_SESSION.md",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    changed = []
    for name in CURRENT_FILES:
        path = ROOT / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        updated = text.replace(args.old, args.new)
        if updated != text:
            changed.append({"file": name,
                            "occurrences": text.count(args.old)})
            if not args.dry_run:
                path.write_text(updated, encoding="utf-8")
    print(json.dumps({"old": args.old, "new": args.new,
                      "dry_run": args.dry_run, "changed": changed},
                     indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
