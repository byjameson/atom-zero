"""Bump the current release pointer in the files users actually read.

Old release notes, version-specific cards and blog posts are never touched.
Only the minimal current-pointer files are rewritten. The new cards and
handoff docs are edited separately, because their prose describes a specific
release and cannot be string-replaced safely.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CURRENT_FILES = (
    "pyproject.toml",
    "src/atomzero/__init__.py",
    "README.md",
)
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if not VERSION_RE.match(args.old) or not VERSION_RE.match(args.new):
        raise SystemExit("versions must look like MAJOR.MINOR.PATCH")
    if args.old == args.new:
        raise SystemExit("old and new versions are identical")
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    init = (ROOT / "src/atomzero/__init__.py").read_text(encoding="utf-8")
    if f'version = "{args.old}"' not in pyproject:
        raise SystemExit(f"pyproject.toml does not contain {args.old}")
    if f'__version__ = "{args.old}"' not in init:
        raise SystemExit(f"src/atomzero/__init__.py does not contain {args.old}")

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
