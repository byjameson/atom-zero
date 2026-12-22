"""Reference fix for web_research.html_to_text EOF parser flush.

Target: src/atomzero/web_research.py:html_to_text lines 52:55.
html_to_text fed the HTML parser but never called parser.close(). With
HTMLParser(convert_charrefs=True), data buffered for a trailing incomplete
character reference (for example a page truncated after "&amp" or "&") is
only flushed by close(); without it the trailing text/title silently
disappeared. Close the parser before joining the extracted parts.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    parser = _Text()
    parser.feed(html)
    text = "\n\n".join(parser.parts)
    return parser.title.strip(), text
'''

NEW_BLOCK = r'''    parser = _Text()
    parser.feed(html)
    parser.close()
    text = "\n\n".join(parser.parts)
    return parser.title.strip(), text
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/web_research.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: html_to_text count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("web_research.html_to_text parser.close fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
