"""Reference fix for doc_ingest._HTMLBlocks.handle_starttag skip handling.

Target: src/atomzero/doc_ingest.py:_HTMLBlocks.handle_starttag lines 111:121.
The parser incremented _skip for script/style/noscript/svg but continued into
the title/heading/block branches for nested tags inside the skip region. That
flushed the visible paragraph buffer on headings or <br> inside <svg> or
<noscript>. Return immediately when entering or while inside a skip region.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        elif tag == "title" and not self._skip:
            self._in_title = True
        elif tag in self._HEADINGS:
            self._flush()
            self._heading_tag = tag
            self._heading_parts = []
        elif tag in self._BLOCKS or tag == "br":
            self._flush()
'''

NEW_BLOCK = r'''    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
            return
        if self._skip:
            return
        if tag == "title":
            self._in_title = True
        elif tag in self._HEADINGS:
            self._flush()
            self._heading_tag = tag
            self._heading_parts = []
        elif tag in self._BLOCKS or tag == "br":
            self._flush()
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_ingest.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            "anchor not unique: doc_ingest._HTMLBlocks.handle_starttag "
            f"count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_ingest._HTMLBlocks.handle_starttag skip guard fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
