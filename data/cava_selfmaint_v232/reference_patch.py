"""Reference fix for claims.link_evidence non-finite min_coverage fallback.

Target: src/atomzero/claims.py:link_evidence (top-level function),
selected lines 143:147 at HEAD 851c0474.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        threshold = float(min_coverage)
    except (TypeError, ValueError):
        threshold = DEFAULT_MIN_COVERAGE
    threshold = max(0.0, min(1.0, threshold))
'''

NEW_BLOCK = '''    try:
        threshold = float(min_coverage)
    except (TypeError, ValueError):
        threshold = DEFAULT_MIN_COVERAGE
    if not (threshold == threshold and abs(threshold) != float("inf")):
        threshold = DEFAULT_MIN_COVERAGE
    threshold = max(0.0, min(1.0, threshold))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/claims.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: link_evidence threshold")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: link_evidence threshold")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("claims link_evidence finite threshold fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
