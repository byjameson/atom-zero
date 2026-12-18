"""Reference fix for support shadowing an explicit identity question."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if any(term in low for term in SUPPORT):
        return "base"
"""

NEW = """    if any(term in low for term in SUPPORT):
        if not any(term in low for term in IDENTITY):
            return "base"
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/routed.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: support branch")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: support branch")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("routed_identity_over_support reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
