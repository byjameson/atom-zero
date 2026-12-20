"""Reference fix for research_queue._clean_pages integer-only validation.

Target: src/atomzero/research_queue.py:_clean_pages (top-level function),
complete function lines 49:56 at HEAD cfc31899 (product code unchanged since
6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _clean_pages(pages) -> int:
    try:
        pages = int(pages)
    except (TypeError, ValueError) as exc:
        raise ResearchQueueError("pages must be an integer") from exc
    if not 1 <= pages <= 5:
        raise ResearchQueueError("pages must be between 1 and 5")
    return pages
'''

NEW_BLOCK = '''def _clean_pages(pages) -> int:
    if isinstance(pages, bool) or not isinstance(pages, int):
        raise ResearchQueueError("pages must be an integer")
    if not 1 <= pages <= 5:
        raise ResearchQueueError("pages must be between 1 and 5")
    return pages
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/research_queue.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _clean_pages")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _clean_pages")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("research_queue _clean_pages integer-only fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
