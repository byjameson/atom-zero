"""Reference fix for citation_gate.CitationGate.probability huge-int overflow.

Target: src/atomzero/citation_gate.py:CitationGate.probability lines 147:152.
probability() converts raw_score with float() but only catches TypeError and
ValueError. An oversized Python int such as 10**400 raises OverflowError, which
escapes instead of being treated as an invalid score and returning 0.0 as the
method does for other non-finite/unconvertible inputs.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        try:
            value = float(raw_score)
        except (TypeError, ValueError):
            return 0.0
        if not math.isfinite(value):
            return 0.0
'''

NEW_BLOCK = r'''        try:
            value = float(raw_score)
        except (TypeError, ValueError, OverflowError):
            return 0.0
        if not math.isfinite(value):
            return 0.0
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/citation_gate.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: CitationGate.probability count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("citation_gate.CitationGate.probability overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
