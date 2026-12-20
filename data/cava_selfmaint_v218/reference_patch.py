"""Reference fix for memory_extractor.parse_proposals non-finite confidence.

Target: src/atomzero/memory_extractor.py:parse_proposals (top-level function),
selected lines 85:93 at HEAD cfc31899 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        confidence = item.get("confidence", 0.5)
        if isinstance(confidence, bool) or not isinstance(
                confidence, (int, float)):
            confidence = 0.5
        try:
            confidence = float(confidence)
        except (OverflowError, TypeError, ValueError):
            confidence = 0.5
        confidence = min(1.0, max(0.0, confidence))
'''

NEW_BLOCK = '''        confidence = item.get("confidence", 0.5)
        if isinstance(confidence, bool) or not isinstance(
                confidence, (int, float)):
            confidence = 0.5
        try:
            confidence = float(confidence)
        except (OverflowError, TypeError, ValueError):
            confidence = 0.5
        if not (confidence == confidence
                and abs(confidence) != float("inf")):
            confidence = 0.5
        confidence = min(1.0, max(0.0, confidence))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_extractor.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: parse_proposals confidence")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: parse_proposals confidence")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("memory_extractor non-finite confidence fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
