"""Reference fix for web_research._Text title leak from skipped elements.

Target: src/atomzero/web_research.py:_Text.handle_starttag lines 29:33.
The HTML text extractor incremented ``_skip`` for script/style/noscript/svg
but still treated a ``<title>`` start tag inside one of those skipped elements
as the document title. Inline SVG icons commonly contain ``<title>`` labels,
so the returned page title was polluted (e.g. "Page TitleIcon Title"). The
fix only opens title capture when not inside a skipped element.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        if tag == "title":
            self._in_title = True
'''

NEW_BLOCK = r'''        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        elif tag == "title" and not self._skip:
            self._in_title = True
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/web_research.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _Text.handle_starttag count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("web_research._Text skipped-title fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
