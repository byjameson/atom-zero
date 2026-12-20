"""Reference fix for FeedbackStore.add non-integer rating validation.

Target: src/atomzero/feedback.py:FeedbackStore.add (method),
selected lines 92:95 at HEAD 6aa52237 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        try:
            rating = int(rating)
        except (TypeError, ValueError) as exc:
            raise FeedbackError("rating must be an integer") from exc
'''

NEW_BLOCK = '''        if isinstance(rating, bool) or not isinstance(rating, int):
            raise FeedbackError("rating must be an integer")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/feedback.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: FeedbackStore.add rating")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: FeedbackStore.add rating")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("feedback add non-integer rating fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
