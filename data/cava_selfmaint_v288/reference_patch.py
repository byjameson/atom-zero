"""Reference fix for web_research.index_url Content-Type case handling.

Target: src/atomzero/web_research.py:index_url (lines 98-99 at base HEAD).
HTTP Content-Type media types are case-insensitive, but index_url checks
'if "html" in ctype' case-sensitively. A response like 'Text/HTML' or
'APPLICATION/XHTML+XML' is treated as plain text, so raw markup is stored and
the HTML title is lost. Lowercase the media type before checking.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if "html" in ctype:
        parsed_title, text = html_to_text(body)
'''

NEW_BLOCK = '''    if "html" in str(ctype or "").lower():
        parsed_title, text = html_to_text(body)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/web_research.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: index_url html content-type check")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: index_url html content-type check")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("web_research.index_url content-type fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
