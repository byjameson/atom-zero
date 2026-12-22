"""Reference fix for citation_gate._parse_threshold numeric overflow fallback.

Target: src/atomzero/citation_gate.py:_parse_threshold lines 55:61.
float(value) raises OverflowError for oversized Python ints such as 10**400;
_parse_threshold only caught (TypeError, ValueError), so CitationGate(threshold=
10**400) leaked OverflowError instead of falling back to the default threshold
(like NaN, inf, strings and None already do).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return max(0.0, min(1.0, number))
'''

NEW_BLOCK = r'''    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number):
        return default
    return max(0.0, min(1.0, number))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/citation_gate.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: citation_gate._parse_threshold count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("citation_gate._parse_threshold overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
